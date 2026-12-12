"""DFIR-IRIS 2.4 (read only).

Auth: `Authorization: Bearer <API key>`. Answers are wrapped as {"status": "success", "message": ..., "data": ...}.
Endpoints used: GET /api/versions and GET /manage/cases/list (case dates come as MM/DD/YYYY).
"""

from datetime import datetime, timezone
from typing import Any

import httpx

from app.services.integrations import ConnectorError, SyncData, TicketData, get_json


def auth_headers(secret: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {secret}"}


def api_base(base_url: str) -> str:
    return base_url.rstrip("/") + "/"


def case_url(base_url: str, case_id: str) -> str:
    return f"{base_url.rstrip('/')}/case?cid={case_id}"


def _data(client: httpx.Client, path: str) -> Any:
    body = get_json(client, path)
    if not isinstance(body, dict) or body.get("status") != "success":
        message = body.get("message") if isinstance(body, dict) else None
        raise ConnectorError(f"IRIS refused {path}: {message or 'unexpected answer'}.")
    return body.get("data")


def _parse_date(value: Any) -> datetime | None:
    try:
        return datetime.strptime(str(value), "%m/%d/%Y").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def test(client: httpx.Client) -> str:
    versions = _data(client, "api/versions")
    if not isinstance(versions, dict):
        raise ConnectorError("IRIS returned no version information.")
    return f"IRIS {versions.get('iris_current', '?')} (API {versions.get('api_current', '?')})"


def sync(client: httpx.Client, base_url: str, _settings: dict[str, Any]) -> SyncData:
    cases = _data(client, "manage/cases/list")
    if not isinstance(cases, list):
        raise ConnectorError("IRIS returned an unexpected case list.")
    data = SyncData()
    for case in cases:
        external_id = str(case.get("case_id", ""))
        if not external_id:
            continue
        status = case.get("state_name") or ("closed" if case.get("case_close_date") else "open")
        data.tickets.append(
            TicketData(
                external_id=external_id,
                title=str(case.get("case_name") or ""),
                status=str(status),
                owner=str(case.get("owner") or ""),
                client=str(case.get("client_name") or ""),
                classification=str(case.get("classification") or ""),
                opened_at=_parse_date(case.get("case_open_date")),
                url=case_url(base_url, external_id),
            )
        )
    data.message = f"{len(data.tickets)} cases"
    return data
