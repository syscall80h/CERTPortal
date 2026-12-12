"""Read-only clients for RTIR, DFIR-IRIS and Velociraptor. Nothing here ever writes to a tool."""

import ssl
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import httpx


class ConnectorError(Exception):
    """A tool could not be reached or answered unexpectedly. The message is shown to admins: never put a secret in it."""


@dataclass
class TicketData:
    external_id: str
    title: str = ""
    status: str = ""
    owner: str = ""
    client: str = ""
    classification: str = ""
    opened_at: datetime | None = None
    url: str = ""


@dataclass
class SyncData:
    tickets: list[TicketData] = field(default_factory=list)
    incident_types: list[str] = field(default_factory=list)
    status: dict[str, Any] = field(default_factory=dict)
    message: str = ""


def tls_verify(settings: dict[str, Any]) -> bool | ssl.SSLContext:
    """httpx `verify` value from a connection's TLS settings. Raises ValueError on an unreadable CA."""
    if not settings.get("verify_tls", True):
        return False
    ca = (settings.get("ca_cert") or "").strip()
    if not ca:
        return True
    try:
        return ssl.create_default_context(cadata=ca)
    except (ssl.SSLError, ValueError) as error:
        raise ValueError("The CA certificate is not a valid PEM certificate.") from error


def get_json(client: httpx.Client, path: str, **params: Any) -> Any:
    """GET a JSON document and turn transport and HTTP failures into readable ConnectorErrors."""
    try:
        response = client.get(path, params=params or None)
    except httpx.ConnectError as error:
        if "CERTIFICATE_VERIFY_FAILED" in str(error):
            raise ConnectorError("TLS certificate verification failed.") from error
        raise ConnectorError("Connection failed: the server cannot be reached.") from error
    except httpx.TimeoutException as error:
        raise ConnectorError("The server did not answer in time.") from error
    except httpx.HTTPError as error:
        raise ConnectorError(f"Request failed ({type(error).__name__}).") from error
    if response.status_code in (401, 403):
        raise ConnectorError(f"HTTP {response.status_code}: the credential was rejected.")
    if response.status_code >= 400:
        raise ConnectorError(f"HTTP {response.status_code} on {path}.")
    try:
        return response.json()
    except ValueError as error:
        raise ConnectorError(f"{path} did not return JSON; check the URL.") from error
