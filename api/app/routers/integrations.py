"""Tool connections (admin), their status, and what the portal read from them. Nothing is written to the tools."""

from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import Field
from sqlalchemy import and_, select
from sqlalchemy.exc import IntegrityError

from app.models import Case, ExternalTicket, IncidentType, IntegrationConnection
from app.schemas import ApiModel
from app.security.deps import AdminUser, CurrentUser, DbSession, client_ip
from app.services import audit
from app.services.crypto import SecretKeyMissing, encrypt
from app.services.integrations import iris, rtir, tls_verify, velociraptor
from app.services.integrations.sync import Runtime, sync_connection, test_connection

router = APIRouter(tags=["integrations"])

Kind = Literal["rtir", "iris", "velociraptor"]
MAX_SECRET = 64_000


def get_runtime() -> Runtime:
    return Runtime()


IntegrationRuntime = Annotated[Runtime, Depends(get_runtime)]


class ConnectionSettings(ApiModel):
    queue: str = Field(default="Incidents", max_length=200)
    classification_field: str = Field(default="Classification", max_length=200)
    verify_tls: bool = True
    ca_cert: str = Field(default="", max_length=MAX_SECRET)


class ConnectionIn(ApiModel):
    name: str = Field(min_length=1, max_length=120)
    base_url: str | None = Field(default=None, max_length=500)
    settings: ConnectionSettings = Field(default_factory=ConnectionSettings)
    enabled: bool = True
    # Write only. Leave empty on update to keep the saved credential.
    secret: str | None = Field(default=None, max_length=MAX_SECRET)


class ConnectionCreate(ConnectionIn):
    kind: Kind


class ConnectionOut(ApiModel):
    id: int
    kind: str
    name: str
    base_url: str | None
    settings: ConnectionSettings
    enabled: bool
    has_secret: bool
    last_test_at: datetime | None
    last_test_ok: bool | None
    last_test_message: str
    last_sync_at: datetime | None
    last_sync_ok: bool | None
    last_sync_message: str


class CollectorStatus(ApiModel):
    id: int
    name: str
    reachable: bool | None
    version: str = ""
    clients_online: int | None = None
    clients_total: int | None = None
    last_seen_at: datetime | None = None
    checked_at: datetime | None = None
    error: str = ""


class IntegrationStatus(ApiModel):
    collectors: list[CollectorStatus]
    # URL templates with an {id} placeholder, from the first enabled connection of each tool.
    ticket_links: dict[str, str]


class ExternalTicketOut(ApiModel):
    id: int
    connection_id: int
    connection_name: str
    kind: str
    external_id: str
    title: str
    status: str
    owner: str
    client: str
    classification: str
    opened_at: datetime | None
    url: str
    linked_case_id: int | None


def _out(connection: IntegrationConnection) -> ConnectionOut:
    return ConnectionOut(
        id=connection.id,
        kind=connection.kind,
        name=connection.name,
        base_url=connection.base_url,
        settings=ConnectionSettings.model_validate(connection.settings or {}),
        enabled=connection.enabled,
        has_secret=connection.secret_encrypted is not None,
        last_test_at=connection.last_test_at,
        last_test_ok=connection.last_test_ok,
        last_test_message=connection.last_test_message,
        last_sync_at=connection.last_sync_at,
        last_sync_ok=connection.last_sync_ok,
        last_sync_message=connection.last_sync_message,
    )


def _invalid(message: str) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, message)


def _apply(connection: IntegrationConnection, body: ConnectionIn) -> list[str]:
    """Validate and copy the body onto the connection. Returns the names of the fields that changed."""
    changed: list[str] = []
    secret = (body.secret or "").strip() or None
    if connection.kind == "velociraptor":
        settings: dict[str, Any] = {}
        base_url = connection.base_url
        if secret:
            try:
                base_url = velociraptor.parse_config(secret)["api_connection_string"]
            except ValueError as error:
                raise _invalid(str(error)) from None
    else:
        base_url = (body.base_url or "").strip().rstrip("/")
        if not base_url.startswith(("https://", "http://")):
            raise _invalid("The URL must start with https:// or http://")
        settings = body.settings.model_dump()
        if connection.kind == "iris":
            settings.pop("queue")
            settings.pop("classification_field")
        try:
            tls_verify(settings)
        except ValueError as error:
            raise _invalid(str(error)) from None
    if secret is None and connection.secret_encrypted is None:
        raise _invalid("A credential is required.")

    for name, value in (("name", body.name.strip()), ("base_url", base_url), ("settings", settings), ("enabled", body.enabled)):
        if getattr(connection, name) != value:
            setattr(connection, name, value)
            changed.append(name)
    if secret:
        try:
            connection.secret_encrypted = encrypt(secret)
        except SecretKeyMissing as error:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from None
        changed.append("secret")
    return changed


def _get(db, connection_id: int) -> IntegrationConnection:
    connection = db.get(IntegrationConnection, connection_id)
    if connection is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Connection not found")
    return connection


def _commit_named(db) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "A connection with this name already exists") from None


@router.get("/integrations/connections")
def list_connections(_: AdminUser, db: DbSession) -> list[ConnectionOut]:
    connections = db.scalars(select(IntegrationConnection).order_by(IntegrationConnection.kind, IntegrationConnection.name))
    return [_out(connection) for connection in connections]


@router.post("/integrations/connections", status_code=status.HTTP_201_CREATED)
def create_connection(body: ConnectionCreate, request: Request, actor: AdminUser, db: DbSession) -> ConnectionOut:
    connection = IntegrationConnection(kind=body.kind, settings={}, enabled=True)
    _apply(connection, body)
    db.add(connection)
    audit.record(db, "integration.created", actor, client_ip(request), kind=body.kind, name=connection.name)
    _commit_named(db)
    return _out(connection)


@router.put("/integrations/connections/{connection_id}")
def update_connection(connection_id: int, body: ConnectionIn, request: Request, actor: AdminUser, db: DbSession) -> ConnectionOut:
    connection = _get(db, connection_id)
    changed = _apply(connection, body)
    if changed:
        audit.record(db, "integration.updated", actor, client_ip(request), connection_id=connection.id, name=connection.name, fields=changed)
    _commit_named(db)
    return _out(connection)


@router.delete("/integrations/connections/{connection_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_connection(connection_id: int, request: Request, actor: AdminUser, db: DbSession) -> None:
    connection = _get(db, connection_id)
    audit.record(db, "integration.deleted", actor, client_ip(request), kind=connection.kind, name=connection.name)
    db.delete(connection)
    db.commit()


@router.post("/integrations/connections/{connection_id}/test")
def test(connection_id: int, request: Request, actor: AdminUser, db: DbSession, runtime: IntegrationRuntime) -> ConnectionOut:
    connection = _get(db, connection_id)
    test_connection(connection, runtime)
    audit.record(db, "integration.tested", actor, client_ip(request), name=connection.name, ok=connection.last_test_ok)
    db.commit()
    return _out(connection)


@router.post("/integrations/connections/{connection_id}/sync")
def sync(connection_id: int, request: Request, actor: AdminUser, db: DbSession, runtime: IntegrationRuntime) -> ConnectionOut:
    connection = _get(db, connection_id)
    if not connection.enabled:
        raise HTTPException(status.HTTP_409_CONFLICT, "Enable the connection before synchronising it")
    if not sync_connection(db, connection, runtime):
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "A synchronisation of this connection is already running")
    audit.record(db, "integration.synced", actor, client_ip(request), name=connection.name, ok=connection.last_sync_ok)
    db.commit()
    return _out(connection)


@router.get("/integrations/status")
def integration_status(_: CurrentUser, db: DbSession) -> IntegrationStatus:
    connections = db.scalars(
        select(IntegrationConnection).where(IntegrationConnection.enabled).order_by(IntegrationConnection.id)
    ).all()
    collectors = []
    links: dict[str, str] = {}
    for connection in connections:
        if connection.kind == "velociraptor":
            state = connection.status or {}
            collectors.append(
                CollectorStatus(
                    id=connection.id,
                    name=connection.name,
                    reachable=state.get("reachable"),
                    version=state.get("version") or "",
                    clients_online=state.get("clients_online"),
                    clients_total=state.get("clients_total"),
                    last_seen_at=state.get("last_seen_at"),
                    checked_at=state.get("checked_at"),
                    error=state.get("error") or "",
                )
            )
        elif connection.kind not in links and connection.base_url:
            tool = rtir.ticket_url if connection.kind == "rtir" else iris.case_url
            links[connection.kind] = tool(connection.base_url, "{id}")
    return IntegrationStatus(collectors=collectors, ticket_links=links)


@router.get("/integrations/tickets")
def list_external_tickets(_: CurrentUser, db: DbSession, kind: Kind | None = None) -> list[ExternalTicketOut]:
    linked = (
        select(Case.id)
        .where(
            and_(IntegrationConnection.kind == "rtir", Case.rtir_ticket_id == ExternalTicket.external_id)
            | and_(IntegrationConnection.kind == "iris", Case.iris_case_id == ExternalTicket.external_id)
        )
        .order_by(Case.id)
        .limit(1)
        .scalar_subquery()
    )
    query = (
        select(ExternalTicket, IntegrationConnection, linked)
        .join(IntegrationConnection, IntegrationConnection.id == ExternalTicket.connection_id)
        .where(IntegrationConnection.enabled)
        .order_by(ExternalTicket.opened_at.desc().nulls_last(), ExternalTicket.id.desc())
        .limit(1000)
    )
    if kind:
        query = query.where(IntegrationConnection.kind == kind)
    return [
        ExternalTicketOut(
            id=ticket.id,
            connection_id=connection.id,
            connection_name=connection.name,
            kind=connection.kind,
            external_id=ticket.external_id,
            title=ticket.title,
            status=ticket.status,
            owner=ticket.owner,
            client=ticket.client,
            classification=ticket.classification,
            opened_at=ticket.opened_at,
            url=ticket.url,
            linked_case_id=case_id,
        )
        for ticket, connection, case_id in db.execute(query)
    ]


@router.get("/incident-types")
def list_incident_types(_: CurrentUser, db: DbSession) -> list[str]:
    return list(db.scalars(select(IncidentType.name).order_by(IncidentType.name)))
