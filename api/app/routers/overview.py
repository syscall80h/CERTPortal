"""Figures for the overview screen."""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter
from sqlalchemy import func, select

from app.config import get_settings
from app.models import Case, PlanningTask, TaskType, TimeEntry, User
from app.routers.cases import CaseSummary, summarize
from app.schemas import ApiModel
from app.security.deps import CurrentUser, DbSession
from app.services.cases import CLOSED_STATUS, CaseHours, case_query, hours_by_case

router = APIRouter(tags=["overview"])

WEEKS_SHOWN = 8
CLOSED_SHOWN = 10
ROTATION_KEYS = ("coordination", "on-call", "triage")


class Kpis(ApiModel):
    active_cases: int
    p1_cases: int
    weighted_hours_this_week: float
    available_today: int
    team_size: int


class WeekHours(ApiModel):
    week_start: date
    hours_weighted: float


class RotationSlot(ApiModel):
    key: str
    label: str
    members: list[str]


class Overview(ApiModel):
    kpis: Kpis
    weekly_hours: list[WeekHours]
    closed_cases: list[CaseSummary]
    rotation: list[RotationSlot]


def _week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


@router.get("/overview")
def overview(_: CurrentUser, db: DbSession) -> Overview:
    tz = ZoneInfo(get_settings().timezone)
    today = datetime.now(tz).date()
    this_week = _week_start(today)
    first_week = this_week - timedelta(weeks=WEEKS_SHOWN - 1)

    weekly = {first_week + timedelta(weeks=index): 0.0 for index in range(WEEKS_SHOWN)}
    rows = db.execute(
        select(TimeEntry.started_at, TimeEntry.weighted_hours).where(TimeEntry.started_at >= datetime.combine(first_week, time(), tz))
    )
    for started_at, weighted in rows:
        week = _week_start(started_at.astimezone(tz).date())
        if week in weekly:
            weekly[week] += float(weighted)

    active = db.execute(select(Case.priority, func.count()).where(Case.status != CLOSED_STATUS).group_by(Case.priority)).all()
    team_size = db.scalar(select(func.count()).select_from(User).where(User.auth_source == "ldap", User.is_active.is_(True))) or 0
    available = db.scalar(
        select(func.count())
        .select_from(PlanningTask)
        .join(TaskType)
        .join(User, User.id == PlanningTask.user_id)
        .where(PlanningTask.day == today, TaskType.key == "incident", User.is_active.is_(True))
    ) or 0

    closed = list(
        db.scalars(case_query().where(Case.status == CLOSED_STATUS).order_by(Case.closed_at.desc().nulls_last()).limit(CLOSED_SHOWN))
    )
    closed_hours = hours_by_case(db, [case.id for case in closed])

    week_days = [this_week + timedelta(days=offset) for offset in range(5)]
    rotation_rows = db.execute(
        select(TaskType.key, TaskType.name, User.display_name)
        .select_from(PlanningTask)
        .join(TaskType)
        .join(User, User.id == PlanningTask.user_id)
        .where(PlanningTask.day.in_(week_days), TaskType.key.in_(ROTATION_KEYS), User.is_active.is_(True))
        .order_by(PlanningTask.day, User.planning_order, User.display_name)
    ).all()
    types = {key: name for key, name in db.execute(select(TaskType.key, TaskType.name).where(TaskType.key.in_(ROTATION_KEYS)))}
    rotation: list[RotationSlot] = []
    for key in ROTATION_KEYS:
        if key not in types:
            continue
        names = list(dict.fromkeys(name for row_key, _, name in rotation_rows if row_key == key))
        rotation.append(RotationSlot(key=key, label=types[key], members=names))

    return Overview(
        kpis=Kpis(
            active_cases=sum(count for _, count in active),
            p1_cases=sum(count for priority, count in active if priority == "P1"),
            weighted_hours_this_week=round(weekly[this_week], 2),
            available_today=available,
            team_size=team_size,
        ),
        weekly_hours=[WeekHours(week_start=week, hours_weighted=round(hours, 2)) for week, hours in weekly.items()],
        closed_cases=[summarize(case, closed_hours.get(case.id, CaseHours()), today) for case in closed],
        rotation=rotation,
    )
