from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.models import Case, TimeEntry, User
from app.schemas import ApiModel
from app.security.deps import AnalystUser, CurrentUser, DbSession, has_role
from app.services.cases import log_activity
from app.services.weighting import weigh

router = APIRouter(prefix="/time-entries", tags=["time entries"])


class TimeRange(ApiModel):
    """A local date and wall-clock range. An end at or before the start means the next day."""

    day: date
    start: time
    end: time


class TimeEntryIn(TimeRange):
    case_id: int
    user_id: int | None = None
    comment: str = Field(default="", max_length=500)


class Preview(ApiModel):
    started_at: datetime
    ended_at: datetime
    raw_minutes: int
    hours_weighted: float
    # Minutes per coefficient, e.g. {"1": 120, "1.5": 60}
    breakdown: dict[str, int]


class TimeEntryOut(ApiModel):
    id: int
    case_id: int
    case_reference: str
    case_codename: str
    user_id: int
    user_name: str
    day: date
    start: str
    end: str
    started_at: datetime
    ended_at: datetime
    raw_minutes: int
    hours_weighted: float
    comment: str


def _tz() -> ZoneInfo:
    return ZoneInfo(get_settings().timezone)


def _resolve(range_: TimeRange) -> tuple[datetime, datetime]:
    if range_.start == range_.end:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Start and end are the same")
    tz = _tz()
    started_at = datetime.combine(range_.day, range_.start.replace(second=0, microsecond=0), tz)
    end_day = range_.day if range_.end > range_.start else range_.day + timedelta(days=1)
    ended_at = datetime.combine(end_day, range_.end.replace(second=0, microsecond=0), tz)
    return started_at.astimezone(UTC), ended_at.astimezone(UTC)


def _weigh(range_: TimeRange) -> Preview:
    started_at, ended_at = _resolve(range_)
    try:
        weighted = weigh(started_at, ended_at, _tz())
    except ValueError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error).capitalize()) from None
    return Preview(
        started_at=started_at,
        ended_at=ended_at,
        raw_minutes=weighted.raw_minutes,
        hours_weighted=float(weighted.weighted_hours),
        breakdown=weighted.breakdown,
    )


def _out(entry: TimeEntry) -> TimeEntryOut:
    tz = _tz()
    local_start = entry.started_at.astimezone(tz)
    return TimeEntryOut(
        id=entry.id,
        case_id=entry.case_id,
        case_reference=entry.case.reference,
        case_codename=entry.case.codename,
        user_id=entry.user_id,
        user_name=entry.user.display_name,
        day=local_start.date(),
        start=local_start.strftime("%H:%M"),
        end=entry.ended_at.astimezone(tz).strftime("%H:%M"),
        started_at=entry.started_at,
        ended_at=entry.ended_at,
        raw_minutes=entry.raw_minutes,
        hours_weighted=float(entry.weighted_hours),
        comment=entry.comment,
    )


def _check_target(actor: User, user_id: int) -> None:
    if user_id != actor.id and not has_role(actor, "lead"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only log your own hours")


def _check_overlap(db: DbSession, user_id: int, started_at: datetime, ended_at: datetime, exclude_id: int | None = None) -> None:
    query = select(TimeEntry).where(TimeEntry.user_id == user_id, TimeEntry.started_at < ended_at, TimeEntry.ended_at > started_at)
    if exclude_id is not None:
        query = query.where(TimeEntry.id != exclude_id)
    clash = db.scalar(query.options(selectinload(TimeEntry.case)).limit(1))
    if clash is not None:
        local = clash.started_at.astimezone(_tz())
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Overlaps an entry on {clash.case.reference} starting {local:%d/%m %H:%M}",
        )


def _summary(entry_hours: float, user: User, comment: str) -> str:
    text = f"{entry_hours:.2f} weighted hours by {user.display_name}."
    return f"{text} {comment}" if comment else text


@router.get("")
def list_entries(
    _: CurrentUser,
    db: DbSession,
    user_id: int | None = Query(default=None, alias="userId"),
    case_id: int | None = Query(default=None, alias="caseId"),
    date_from: date | None = Query(default=None, alias="from"),
    date_to: date | None = Query(default=None, alias="to"),
) -> list[TimeEntryOut]:
    tz = _tz()
    query = select(TimeEntry).options(selectinload(TimeEntry.case), selectinload(TimeEntry.user)).order_by(TimeEntry.started_at.desc())
    if user_id is not None:
        query = query.where(TimeEntry.user_id == user_id)
    if case_id is not None:
        query = query.where(TimeEntry.case_id == case_id)
    if date_from is not None:
        query = query.where(TimeEntry.started_at >= datetime.combine(date_from, time(), tz))
    if date_to is not None:
        query = query.where(TimeEntry.started_at < datetime.combine(date_to + timedelta(days=1), time(), tz))
    return [_out(entry) for entry in db.scalars(query.limit(1000))]


@router.post("/preview")
def preview(body: TimeRange, _: AnalystUser) -> Preview:
    return _weigh(body)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_entry(body: TimeEntryIn, actor: AnalystUser, db: DbSession) -> TimeEntryOut:
    user_id = body.user_id or actor.id
    _check_target(actor, user_id)
    owner = db.get(User, user_id)
    if owner is None or owner.auth_source != "ldap" or not owner.is_active:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown or inactive member")
    case = db.get(Case, body.case_id)
    if case is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown case")
    weighted = _weigh(body)
    _check_overlap(db, user_id, weighted.started_at, weighted.ended_at)
    entry = TimeEntry(
        case_id=case.id,
        user_id=user_id,
        started_at=weighted.started_at,
        ended_at=weighted.ended_at,
        raw_minutes=weighted.raw_minutes,
        weighted_hours=Decimal(str(weighted.hours_weighted)),
        comment=body.comment.strip(),
    )
    db.add(entry)
    log_activity(db, case, actor, "Hours logged", _summary(weighted.hours_weighted, owner, entry.comment))
    db.commit()
    db.refresh(entry)
    return _out(entry)


def _load_entry(db: DbSession, entry_id: int, actor: User) -> TimeEntry:
    entry = db.get(TimeEntry, entry_id)
    if entry is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Entry not found")
    _check_target(actor, entry.user_id)
    return entry


@router.put("/{entry_id}")
def update_entry(entry_id: int, body: TimeEntryIn, actor: AnalystUser, db: DbSession) -> TimeEntryOut:
    entry = _load_entry(db, entry_id, actor)
    if body.user_id is not None and body.user_id != entry.user_id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "An entry cannot move to another member")
    case = db.get(Case, body.case_id)
    if case is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown case")
    weighted = _weigh(body)
    _check_overlap(db, entry.user_id, weighted.started_at, weighted.ended_at, exclude_id=entry.id)
    entry.case_id = case.id
    entry.started_at = weighted.started_at
    entry.ended_at = weighted.ended_at
    entry.raw_minutes = weighted.raw_minutes
    entry.weighted_hours = Decimal(str(weighted.hours_weighted))
    entry.comment = body.comment.strip()
    log_activity(db, case, actor, "Hours corrected", _summary(weighted.hours_weighted, entry.user, entry.comment))
    db.commit()
    db.refresh(entry)
    return _out(entry)


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_entry(entry_id: int, actor: AnalystUser, db: DbSession) -> None:
    entry = _load_entry(db, entry_id, actor)
    log_activity(db, entry.case, actor, "Hours removed", f"{float(entry.weighted_hours):.2f} weighted hours by {entry.user.display_name}.", "warn")
    db.delete(entry)
    db.commit()
