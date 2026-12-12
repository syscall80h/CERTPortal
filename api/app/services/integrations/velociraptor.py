"""Velociraptor 0.76 server status over the gRPC API (read only VQL queries).

The secret is the API client file from `velociraptor config api_client`: it holds the server address,
the CA and the client certificate and key.
"""

import json
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import Any

import yaml

from app.services.integrations import ConnectorError, SyncData

REQUIRED_KEYS = ("api_connection_string", "ca_certificate", "client_cert", "client_private_key")
# A client counts as online when it checked in during this window.
ONLINE_WINDOW = timedelta(minutes=15)

# scope() needs no permission; on the server `config.Version` holds the running version. info() would need MACHINE_STATE.
VERSION_QUERY = "SELECT config.Version.Version AS Version FROM scope()"
CLIENTS_QUERY = "SELECT last_seen_at FROM clients()"

# Runs one VQL query against the server described by the API client config and returns its rows.
QueryRunner = Callable[[dict[str, Any], str, float], list[dict[str, Any]]]


def parse_config(text: str) -> dict[str, Any]:
    try:
        config = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise ValueError("The API client file is not valid YAML.") from error
    if not isinstance(config, dict) or any(not config.get(key) for key in REQUIRED_KEYS):
        raise ValueError("The API client file must contain " + ", ".join(REQUIRED_KEYS) + ".")
    return config


def grpc_runner(config: dict[str, Any], query: str, timeout: float) -> list[dict[str, Any]]:
    import grpc
    from pyvelociraptor import api_pb2, api_pb2_grpc

    credentials = grpc.ssl_channel_credentials(
        root_certificates=config["ca_certificate"].encode(),
        private_key=config["client_private_key"].encode(),
        certificate_chain=config["client_cert"].encode(),
    )
    # Velociraptor's self-signed server certificate is issued for this name, not for the host.
    options = (("grpc.ssl_target_name_override", "VelociraptorServer"),)
    rows: list[dict[str, Any]] = []
    try:
        with grpc.secure_channel(config["api_connection_string"], credentials, options) as channel:
            request = api_pb2.VQLCollectorArgs(max_wait=1, max_row=1000, Query=[api_pb2.VQLRequest(Name="certportal", VQL=query)])
            for response in api_pb2_grpc.APIStub(channel).Query(request, timeout=timeout):
                if response.Response:
                    rows.extend(json.loads(response.Response))
    except grpc.RpcError as error:
        raise ConnectorError(f"gRPC call failed: {error.code().name}.") from error
    return rows


def _seen(value: Any) -> datetime | None:
    # last_seen_at is in microseconds since the epoch; 0 means never.
    if not isinstance(value, (int, float)) or value <= 0:
        return None
    return datetime.fromtimestamp(value / 1_000_000, tz=timezone.utc)


def read_status(config: dict[str, Any], runner: QueryRunner, timeout: float, now: datetime) -> dict[str, Any]:
    version_rows = runner(config, VERSION_QUERY, timeout)
    seen = [_seen(row.get("last_seen_at")) for row in runner(config, CLIENTS_QUERY, timeout)]
    seen_at = [moment for moment in seen if moment]
    return {
        "reachable": True,
        "version": str(version_rows[0].get("Version") or "") if version_rows else "",
        "clients_total": len(seen),
        "clients_online": sum(1 for moment in seen_at if now - moment <= ONLINE_WINDOW),
        "last_seen_at": max(seen_at).isoformat() if seen_at else None,
        "checked_at": now.isoformat(),
    }


def test(config: dict[str, Any], runner: QueryRunner, timeout: float) -> str:
    rows = runner(config, VERSION_QUERY, timeout)
    version = rows[0].get("Version") if rows else None
    return f"Velociraptor {version}" if version else "Velociraptor answered (version not reported)"


def sync(config: dict[str, Any], runner: QueryRunner, timeout: float, now: datetime) -> SyncData:
    status = read_status(config, runner, timeout, now)
    return SyncData(status=status, message=f"{status['clients_online']} of {status['clients_total']} clients online")
