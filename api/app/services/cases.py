"""Case read models, permissions and the activity log."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Case, CaseActivity, CaseContact, CaseMember, TimeEntry, User
from app.security.deps import has_role
from app.security.sessions import now

PROCESS_STEP_COUNT = 6
ANALYSIS_TASK_COUNT = 4
CLOSED_STATUS = "billing"


def can_edit_case(user: User, case: Case) -> bool:
    """Leads and admins edit any case; analysts only the cases they work on."""
    if has_role(user, "lead"):
        return True
    return has_role(user, "analyst") and any(member.user_id == user.id for member in case.members)


def log_activity(db: Session, case: Case, actor: User | None, title: str, body: str = "", tone: str = "info") -> None:
    db.add(
        CaseActivity(
            case_id=case.id,
            actor_id=actor.id if actor else None,
            actor_label=actor.display_name if actor else "CERTPortal",
            tone=tone,
            title=title,
            body=body,
        )
    )
    case.last_activity_at = now()


@dataclass(frozen=True)
class CaseHours:
    raw_minutes: int = 0
    weighted_hours: Decimal = Decimal(0)


def hours_by_case(db: Session, case_ids: list[int] | None = None) -> dict[int, CaseHours]:
    query = select(TimeEntry.case_id, func.sum(TimeEntry.raw_minutes), func.sum(TimeEntry.weighted_hours)).group_by(TimeEntry.case_id)
    if case_ids is not None:
        query = query.where(TimeEntry.case_id.in_(case_ids))
    return {case_id: CaseHours(int(raw or 0), Decimal(weighted or 0)) for case_id, raw, weighted in db.execute(query)}


def hours_by_member(db: Session, case_id: int) -> dict[int, CaseHours]:
    query = (
        select(TimeEntry.user_id, func.sum(TimeEntry.raw_minutes), func.sum(TimeEntry.weighted_hours))
        .where(TimeEntry.case_id == case_id)
        .group_by(TimeEntry.user_id)
    )
    return {user_id: CaseHours(int(raw or 0), Decimal(weighted or 0)) for user_id, raw, weighted in db.execute(query)}


def case_query():
    return select(Case).options(
        selectinload(Case.client),
        selectinload(Case.members).selectinload(CaseMember.user),
        selectinload(Case.contacts).selectinload(CaseContact.contact),
    )


def days_open(case: Case, today: date) -> int:
    end = case.closed_at.date() if case.closed_at else today
    return max((end - case.opened_on).days, 0)


def lead_of(case: Case) -> User | None:
    return next((member.user for member in case.members if member.is_lead), None)


def project_manager_of(case: Case) -> str | None:
    return next((link.contact.name for link in case.contacts if link.is_pm), None)


def set_closed_state(case: Case, status: str) -> None:
    if status == CLOSED_STATUS and case.closed_at is None:
        case.closed_at = now()
    elif status != CLOSED_STATUS:
        case.closed_at = None


def to_hours(minutes: int) -> float:
    return round(minutes / 60, 2)


def latest_first(entries: list[CaseActivity]) -> list[CaseActivity]:
    return sorted(entries, key=lambda entry: (entry.at or datetime.min, entry.id), reverse=True)
