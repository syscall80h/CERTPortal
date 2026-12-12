"""Read access to the audit log (admin)."""

from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.config import get_settings
from app.models import AuditEvent
from app.schemas import ApiModel
from app.security.deps import AdminUser, DbSession

router = APIRouter(prefix="/audit", tags=["audit"])


class AuditEventOut(ApiModel):
    id: int
    at: datetime
    actor_label: str
    event: str
    detail: dict[str, Any]
    ip: str | None


def _start_of(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=ZoneInfo(get_settings().timezone))


@router.get("")
def list_events(
    _: AdminUser,
    db: DbSession,
    from_: date | None = Query(default=None, alias="from"),
    to: date | None = None,
    actor: str | None = Query(default=None, max_length=200),
    event: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=200, ge=1, le=1000),
) -> list[AuditEventOut]:
    """Newest first. `actor` matches part of the account name; `event` matches the type or its prefix (`auth.`)."""
    query = select(AuditEvent).order_by(AuditEvent.at.desc(), AuditEvent.id.desc()).limit(limit)
    if from_:
        query = query.where(AuditEvent.at >= _start_of(from_))
    if to:
        query = query.where(AuditEvent.at < _start_of(to + timedelta(days=1)))
    if actor:
        query = query.where(AuditEvent.actor_label.icontains(actor, autoescape=True))
    if event:
        query = query.where(AuditEvent.event.startswith(event, autoescape=True))
    return [AuditEventOut.model_validate(item) for item in db.scalars(query)]


@router.get("/event-types")
def list_event_types(_: AdminUser, db: DbSession) -> list[str]:
    return list(db.scalars(select(AuditEvent.event).distinct().order_by(AuditEvent.event)))
