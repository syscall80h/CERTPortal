"""RTIR 5 through the RT REST2 API (read only).

Auth: `Authorization: token <auth token>`. Endpoints used: GET /REST/2.0/rt, /tickets, /customfields,
/customfield/:id/values. Collections are paged with at most 100 items a page.
"""

import json
from datetime import datetime
from typing import Any

import httpx

from app.services.integrations import ConnectorError, SyncData, TicketData, get_json

PER_PAGE = 100
# The newest tickets of the queue are kept; older ones fall out of the portal's cache.
MAX_PAGES = 10


def auth_headers(secret: str) -> dict[str, str]:
    return {"Authorization": f"token {secret}"}


def api_base(base_url: str) -> str:
    return base_url.rstrip("/") + "/REST/2.0/"


def ticket_url(base_url: str, ticket_id: str) -> str:
    return f"{base_url.rstrip('/')}/RTIR/Display.html?id={ticket_id}"


def _quote(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _paged(client: httpx.Client, path: str, **params: Any) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for page in range(1, MAX_PAGES + 1):
        body = get_json(client, path, page=page, per_page=PER_PAGE, **params)
        if not isinstance(body, dict) or not isinstance(body.get("items"), list):
            raise ConnectorError(f"Unexpected answer from {path}.")
        items.extend(body["items"])
        if page >= int(body.get("pages") or 1):
            break
    return items


def _parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value or value.startswith("1970-01-01"):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _custom_field(ticket: dict[str, Any], name: str) -> str:
    for field in ticket.get("CustomFields") or []:
        if isinstance(field, dict) and field.get("name") == name:
            values = field.get("values") or []
            return ", ".join(str(value) for value in values)
    return ""


def test(client: httpx.Client) -> str:
    body = get_json(client, "rt")
    if not isinstance(body, dict) or "Version" not in body:
        raise ConnectorError("This URL does not answer like RT: GET /REST/2.0/rt has no version.")
    plugins = body.get("Plugins") or []
    rtir = " with RTIR" if any("RT::IR" in str(plugin) for plugin in plugins) else " (RTIR plugin not reported)"
    return f"RT {body['Version']}{rtir}"


def sync(client: httpx.Client, base_url: str, settings: dict[str, Any]) -> SyncData:
    queue = settings.get("queue") or "Incidents"
    field_name = settings.get("classification_field") or "Classification"
    tickets = _paged(
        client,
        "tickets",
        query=f"Queue = {_quote(queue)}",
        orderby="Created",
        order="DESC",
        fields="Subject,Status,Owner,Created,CustomFields",
    )
    data = SyncData()
    for ticket in tickets:
        external_id = str(ticket.get("id", ""))
        if not external_id:
            continue
        owner = ticket.get("Owner")
        owner_name = str(owner.get("id", "")) if isinstance(owner, dict) else str(owner or "")
        data.tickets.append(
            TicketData(
                external_id=external_id,
                title=str(ticket.get("Subject") or ""),
                status=str(ticket.get("Status") or ""),
                owner="" if owner_name == "Nobody" else owner_name,
                classification=_custom_field(ticket, field_name),
                opened_at=_parse_time(ticket.get("Created")),
                url=ticket_url(base_url, external_id),
            )
        )

    fields = _paged(client, "customfields", query=json.dumps([{"field": "Name", "value": field_name}]))
    names: set[str] = set()
    for field in fields:
        for value in _paged(client, f"customfield/{field.get('id')}/values"):
            if value.get("name"):
                names.add(str(value["name"]))
    data.incident_types = sorted(names)
    data.message = f"{len(data.tickets)} tickets from {queue}, {len(names)} classifications"
    return data
