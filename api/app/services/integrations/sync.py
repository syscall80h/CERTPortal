"""Test and synchronise configured connections, and record the outcome on the connection."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from sqlalchemy import delete, func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import AuditEvent, ExternalTicket, IncidentType, IntegrationConnection
from app.services.crypto import SecretKeyMissing, decrypt
from app.services.integrations import ConnectorError, SyncData, iris, rtir, tls_verify, velociraptor

HTTP_TOOLS = {"rtir": rtir, "iris": iris}
AUDIT_RETENTION = timedelta(days=365)
# First key of the Postgres advisory lock taken while a connection syncs; the second is the connection id.
SYNC_LOCK_CLASS = 4207


@dataclass
class Runtime:
    """How the portal reaches the tools. Tests replace the transport and the Velociraptor runner."""

    transport: httpx.BaseTransport | None = None
    velociraptor_runner: velociraptor.QueryRunner = velociraptor.grpc_runner

    def http_client(self, connection: IntegrationConnection, secret: str) -> httpx.Client:
        tool = HTTP_TOOLS[connection.kind]
        try:
            verify = tls_verify(connection.settings or {})
        except ValueError as error:
            raise ConnectorError(str(error)) from error
        return httpx.Client(
            base_url=tool.api_base(connection.base_url or ""),
            headers={**tool.auth_headers(secret), "Accept": "application/json"},
            timeout=get_settings().integration_timeout_seconds,
            verify=verify,
            transport=self.transport,
            follow_redirects=False,
        )


def _secret(connection: IntegrationConnection) -> str:
    if not connection.secret_encrypted:
        raise ConnectorError("No credential is saved for this connection.")
    try:
        return decrypt(connection.secret_encrypted)
    except SecretKeyMissing as error:
        raise ConnectorError(str(error)) from error


def _velociraptor_config(secret: str) -> dict[str, Any]:
    try:
        return velociraptor.parse_config(secret)
    except ValueError as error:
        raise ConnectorError(str(error)) from error


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _test(connection: IntegrationConnection, runtime: Runtime) -> str:
    try:
        return _call_test(connection, runtime)
    except (KeyError, TypeError, AttributeError, ValueError) as error:
        raise ConnectorError(f"Unexpected answer from the tool ({type(error).__name__}).") from error


def _fetch(connection: IntegrationConnection, runtime: Runtime) -> SyncData:
    try:
        return _call_fetch(connection, runtime)
    except (KeyError, TypeError, AttributeError, ValueError) as error:
        raise ConnectorError(f"Unexpected answer from the tool ({type(error).__name__}).") from error


def _call_test(connection: IntegrationConnection, runtime: Runtime) -> str:
    secret = _secret(connection)
    timeout = get_settings().integration_timeout_seconds
    if connection.kind == "velociraptor":
        return velociraptor.test(_velociraptor_config(secret), runtime.velociraptor_runner, timeout)
    with runtime.http_client(connection, secret) as client:
        return HTTP_TOOLS[connection.kind].test(client)


def _call_fetch(connection: IntegrationConnection, runtime: Runtime) -> SyncData:
    secret = _secret(connection)
    timeout = get_settings().integration_timeout_seconds
    if connection.kind == "velociraptor":
        return velociraptor.sync(_velociraptor_config(secret), runtime.velociraptor_runner, timeout, _now())
    with runtime.http_client(connection, secret) as client:
        return HTTP_TOOLS[connection.kind].sync(client, connection.base_url or "", connection.settings or {})


def test_connection(connection: IntegrationConnection, runtime: Runtime) -> None:
    """Check the credential and the URL. The caller commits."""
    connection.last_test_at = _now()
    try:
        connection.last_test_message = _test(connection, runtime)
        connection.last_test_ok = True
    except ConnectorError as error:
        connection.last_test_message = str(error)
        connection.last_test_ok = False


def _store_tickets(db: Session, connection: IntegrationConnection, data: SyncData) -> None:
    ids = [ticket.external_id for ticket in data.tickets]
    db.execute(
        delete(ExternalTicket).where(ExternalTicket.connection_id == connection.id, ExternalTicket.external_id.not_in(ids))
    )
    if not data.tickets:
        return
    rows = [{"connection_id": connection.id, **vars(ticket)} for ticket in data.tickets]
    statement = insert(ExternalTicket).values(rows)
    updated = {name: statement.excluded[name] for name in rows[0] if name not in ("connection_id", "external_id")}
    db.execute(
        statement.on_conflict_do_update(
            constraint="uq_external_tickets_ref", set_={**updated, "synced_at": func.now()}
        )
    )


def _store_incident_types(db: Session, names: list[str]) -> None:
    if names:
        db.execute(insert(IncidentType).values([{"name": name, "source": "rtir"} for name in names]).on_conflict_do_nothing())


def sync_connection(db: Session, connection: IntegrationConnection, runtime: Runtime) -> bool:
    """Read the tool and refresh the portal's copy. Returns False when another sync of it is running.

    The caller commits; the advisory lock is held until then.
    """
    locked = db.execute(
        text("SELECT pg_try_advisory_xact_lock(:class, :id)"), {"class": SYNC_LOCK_CLASS, "id": connection.id}
    ).scalar_one()
    if not locked:
        return False
    connection.last_sync_at = _now()
    try:
        data = _fetch(connection, runtime)
    except ConnectorError as error:
        connection.last_sync_ok = False
        connection.last_sync_message = str(error)
        if connection.kind == "velociraptor":
            connection.status = {
                **(connection.status or {}),
                "reachable": False,
                "error": str(error),
                "checked_at": connection.last_sync_at.isoformat(),
            }
        return True
    connection.last_sync_ok = True
    connection.last_sync_message = data.message
    if connection.kind == "velociraptor":
        connection.status = data.status
    else:
        _store_tickets(db, connection, data)
        _store_incident_types(db, data.incident_types)
    return True


def sync_all(db: Session, runtime: Runtime) -> int:
    """Synchronise every enabled connection, committing after each. Returns how many were synchronised."""
    done = 0
    ids = db.scalars(select(IntegrationConnection.id).where(IntegrationConnection.enabled).order_by(IntegrationConnection.id)).all()
    for connection_id in ids:
        connection = db.get(IntegrationConnection, connection_id)
        if connection is None or not connection.enabled:
            continue
        if sync_connection(db, connection, runtime):
            done += 1
        db.commit()
    return done


def run_cycle(db: Session, runtime: Runtime) -> tuple[int, int]:
    """One worker cycle: synchronise the tools, then drop audit events past the retention period."""
    done = sync_all(db, runtime)
    purged = db.execute(delete(AuditEvent).where(AuditEvent.at < _now() - AUDIT_RETENTION)).rowcount
    db.commit()
    return done, purged
