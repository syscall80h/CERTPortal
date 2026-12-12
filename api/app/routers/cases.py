from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, status
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.models import Case, CaseActivity, CaseContact, CaseMember, Client, Contact, TimeEntry, User
from app.schemas import ApiModel
from app.security.deps import AnalystUser, CurrentUser, DbSession, LeadUser
from app.services.cases import (
    ANALYSIS_TASK_COUNT,
    PROCESS_STEP_COUNT,
    CaseHours,
    can_edit_case,
    case_query,
    days_open,
    hours_by_case,
    hours_by_member,
    lead_of,
    log_activity,
    project_manager_of,
    set_closed_state,
    to_hours,
)
from app.services.codenames import new_codename

router = APIRouter(prefix="/cases", tags=["cases"])

Status = Literal["new", "ongoing", "pending", "cleaning", "billing"]
Priority = Literal["P1", "P2", "P3"]
STEP_LABELS = ("Acquisition", "Analysis", "Report", "Review", "Cleaning", "Validation")


class Ref(ApiModel):
    id: int
    name: str


class CaseSummary(ApiModel):
    id: int
    reference: str
    codename: str
    client: Ref
    incident_type: str
    priority: Priority
    status: Status
    step_index: int
    analysis_task_index: int
    opened_on: date
    closed_at: datetime | None
    last_activity_at: datetime
    days_open: int
    hours_budget: float
    hours_raw: float
    hours_weighted: float
    lead: Ref | None
    project_manager: str | None
    contract_label: str
    billing_label: str
    drps_tags: list[str]
    rtir_ticket_id: str | None
    iris_case_id: str | None


class TeamMemberOut(ApiModel):
    user_id: int
    display_name: str
    avatar_color: str
    is_lead: bool
    case_role: str
    hours_raw: float
    hours_weighted: float


class CaseContactOut(ApiModel):
    id: int
    name: str
    title: str | None
    email: str | None
    phone: str | None
    is_pm: bool


class ActivityOut(ApiModel):
    id: int
    at: datetime
    actor_label: str
    tone: str
    title: str
    body: str


class DailyHours(ApiModel):
    day: date
    hours_weighted: float


class CaseDetail(CaseSummary):
    team: list[TeamMemberOut]
    contacts: list[CaseContactOut]
    activity: list[ActivityOut]
    daily_hours: list[DailyHours]


class CaseCreate(ApiModel):
    client_id: int
    incident_type: str = Field(min_length=1, max_length=120)
    priority: Priority = "P2"
    codename: str | None = Field(default=None, max_length=80)
    contract_label: str = Field(default="", max_length=200)
    hours_budget: Decimal = Field(default=Decimal(0), ge=0, max_digits=10, decimal_places=2)
    billing_label: str = Field(default="", max_length=200)
    drps_tags: list[str] = Field(default_factory=list, max_length=20)
    rtir_ticket_id: str | None = Field(default=None, max_length=64)
    iris_case_id: str | None = Field(default=None, max_length=64)
    opened_on: date | None = None


class CaseUpdate(ApiModel):
    client_id: int | None = None
    incident_type: str | None = Field(default=None, min_length=1, max_length=120)
    priority: Priority | None = None
    codename: str | None = Field(default=None, min_length=1, max_length=80)
    status: Status | None = None
    step_index: int | None = Field(default=None, ge=0, lt=PROCESS_STEP_COUNT)
    analysis_task_index: int | None = Field(default=None, ge=0, lt=ANALYSIS_TASK_COUNT)
    contract_label: str | None = Field(default=None, max_length=200)
    hours_budget: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    billing_label: str | None = Field(default=None, max_length=200)
    drps_tags: list[str] | None = Field(default=None, max_length=20)
    rtir_ticket_id: str | None = Field(default=None, max_length=64)
    iris_case_id: str | None = Field(default=None, max_length=64)


class AnalystAssignment(ApiModel):
    user_id: int
    case_role: str = Field(default="", max_length=120)


class TeamUpdate(ApiModel):
    lead_id: int | None
    lead_role: str = Field(default="Lead", max_length=120)
    analysts: list[AnalystAssignment] = Field(default_factory=list)


class ContactLink(ApiModel):
    contact_id: int
    is_pm: bool = False


def summarize(case: Case, hours: CaseHours, today: date) -> CaseSummary:
    lead = lead_of(case)
    return CaseSummary(
        id=case.id,
        reference=case.reference,
        codename=case.codename,
        client=Ref(id=case.client.id, name=case.client.name),
        incident_type=case.incident_type,
        priority=case.priority,
        status=case.status,
        step_index=case.step_index,
        analysis_task_index=case.analysis_task_index,
        opened_on=case.opened_on,
        closed_at=case.closed_at,
        last_activity_at=case.last_activity_at,
        days_open=days_open(case, today),
        hours_budget=float(case.hours_budget),
        hours_raw=to_hours(hours.raw_minutes),
        hours_weighted=float(hours.weighted_hours),
        lead=Ref(id=lead.id, name=lead.display_name) if lead else None,
        project_manager=project_manager_of(case),
        contract_label=case.contract_label,
        billing_label=case.billing_label,
        drps_tags=list(case.drps_tags or []),
        rtir_ticket_id=case.rtir_ticket_id,
        iris_case_id=case.iris_case_id,
    )


def _today() -> date:
    return datetime.now(ZoneInfo(get_settings().timezone)).date()


def _load_case(db: DbSession, case_id: int) -> Case:
    case = db.scalar(case_query().where(Case.id == case_id))
    if case is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Case not found")
    return case


def _detail(db: DbSession, case: Case) -> CaseDetail:
    member_hours = hours_by_member(db, case.id)
    total = hours_by_case(db, [case.id]).get(case.id, CaseHours())
    activity = db.scalars(
        select(CaseActivity).where(CaseActivity.case_id == case.id).order_by(CaseActivity.at.desc(), CaseActivity.id.desc()).limit(200)
    )
    tz = ZoneInfo(get_settings().timezone)
    daily: dict[date, Decimal] = {}
    for started_at, weighted in db.execute(select(TimeEntry.started_at, TimeEntry.weighted_hours).where(TimeEntry.case_id == case.id)):
        day = started_at.astimezone(tz).date()
        daily[day] = daily.get(day, Decimal(0)) + weighted
    members = sorted(case.members, key=lambda member: (not member.is_lead, member.user.display_name))
    return CaseDetail(
        **summarize(case, total, _today()).model_dump(),
        team=[
            TeamMemberOut(
                user_id=member.user_id,
                display_name=member.user.display_name,
                avatar_color=member.user.avatar_color,
                is_lead=member.is_lead,
                case_role=member.case_role,
                hours_raw=to_hours(member_hours.get(member.user_id, CaseHours()).raw_minutes),
                hours_weighted=float(member_hours.get(member.user_id, CaseHours()).weighted_hours),
            )
            for member in members
        ],
        contacts=[
            CaseContactOut(
                id=link.contact.id,
                name=link.contact.name,
                title=link.contact.title,
                email=link.contact.email,
                phone=link.contact.phone,
                is_pm=link.is_pm,
            )
            for link in sorted(case.contacts, key=lambda link: (not link.is_pm, link.contact.name))
        ],
        activity=[ActivityOut.model_validate(entry) for entry in activity],
        daily_hours=[DailyHours(day=day, hours_weighted=float(value)) for day, value in sorted(daily.items())],
    )


def _require_edit(user: User, case: Case) -> None:
    if not can_edit_case(user, case):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the case team or a lead can change this case")


@router.get("")
def list_cases(_: CurrentUser, db: DbSession) -> list[CaseSummary]:
    cases = list(db.scalars(case_query().order_by(Case.last_activity_at.desc())))
    hours = hours_by_case(db)
    today = _today()
    return [summarize(case, hours.get(case.id, CaseHours()), today) for case in cases]


@router.get("/{case_id}")
def get_case(case_id: int, _: CurrentUser, db: DbSession) -> CaseDetail:
    return _detail(db, _load_case(db, case_id))


@router.post("", status_code=status.HTTP_201_CREATED)
def create_case(body: CaseCreate, user: AnalystUser, db: DbSession) -> CaseDetail:
    if db.get(Client, body.client_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown client")
    fields = body.model_dump(exclude={"codename", "opened_on"})
    case = Case(
        **fields,
        codename=(body.codename or "").strip().upper() or new_codename(db),
        opened_on=body.opened_on or _today(),
        status="new",
    )
    db.add(case)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "This codename is already used") from None
    # An analyst who opens a case works on it; a lead assigns the team separately.
    if user.role == "analyst":
        db.add(CaseMember(case_id=case.id, user_id=user.id, is_lead=False, case_role="Analyst"))
    log_activity(db, case, user, "Case opened", f"{case.incident_type} for {db.get(Client, body.client_id).name}.")
    db.commit()
    return _detail(db, _load_case(db, case.id))


@router.patch("/{case_id}")
def update_case(case_id: int, body: CaseUpdate, user: AnalystUser, db: DbSession) -> CaseDetail:
    case = _load_case(db, case_id)
    _require_edit(user, case)
    changes = body.model_dump(exclude_unset=True)
    for nullable in ("rtir_ticket_id", "iris_case_id"):
        if nullable in changes and changes[nullable] is not None:
            changes[nullable] = changes[nullable].strip() or None
    if "client_id" in changes and db.get(Client, changes["client_id"]) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown client")
    for required in ("client_id", "incident_type", "priority", "codename", "status", "step_index", "analysis_task_index", "hours_budget"):
        if required in changes and changes[required] is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{required} cannot be empty")
    if "codename" in changes:
        changes["codename"] = changes["codename"].strip().upper()

    before = {field: getattr(case, field) for field in changes}
    for field, value in changes.items():
        setattr(case, field, value)
    if "status" in changes:
        set_closed_state(case, case.status)

    if "status" in changes and before["status"] != case.status:
        tone = "success" if case.status == "billing" else "info"
        log_activity(db, case, user, f"Status: {case.status.title()}", f"Was {before['status'].title()}.", tone)
    if "step_index" in changes and before["step_index"] != case.step_index:
        log_activity(db, case, user, f"Step: {STEP_LABELS[case.step_index]}", f"Was {STEP_LABELS[before['step_index']]}.")
    other = sorted(field for field in changes if field not in ("status", "step_index") and before[field] != getattr(case, field))
    if other:
        log_activity(db, case, user, "Case details updated", ", ".join(field.replace("_", " ") for field in other).capitalize() + ".")
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "This codename is already used") from None
    return _detail(db, _load_case(db, case_id))


@router.put("/{case_id}/team")
def set_team(case_id: int, body: TeamUpdate, user: LeadUser, db: DbSession) -> CaseDetail:
    case = _load_case(db, case_id)
    wanted = {assignment.user_id: assignment.case_role for assignment in body.analysts}
    if body.lead_id is not None:
        wanted.pop(body.lead_id, None)
    ids = set(wanted) | ({body.lead_id} if body.lead_id is not None else set())
    members = {member.id: member for member in db.scalars(select(User).where(User.id.in_(ids)))}
    for user_id in ids:
        member = members.get(user_id)
        if member is None or member.auth_source != "ldap":
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Unknown member {user_id}")
    # Inactive members can stay on a case they already worked on, but cannot be newly assigned.
    current = {member.user_id for member in case.members}
    for user_id in ids - current:
        if not members[user_id].is_active:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{members[user_id].display_name} is inactive")

    previous_lead = lead_of(case)
    case.members.clear()
    db.flush()
    if body.lead_id is not None:
        case.members.append(CaseMember(user_id=body.lead_id, is_lead=True, case_role=body.lead_role))
    for user_id, role in wanted.items():
        case.members.append(CaseMember(user_id=user_id, is_lead=False, case_role=role))

    names = [members[body.lead_id].display_name + " (lead)"] if body.lead_id is not None else []
    names += [members[user_id].display_name for user_id in wanted]
    lead_changed = (previous_lead.id if previous_lead else None) != body.lead_id
    log_activity(db, case, user, "Lead reassigned" if lead_changed else "Team updated", ", ".join(names) + "." if names else "No one assigned.")
    db.commit()
    return _detail(db, _load_case(db, case_id))


@router.put("/{case_id}/contacts")
def set_contacts(case_id: int, body: list[ContactLink], user: LeadUser, db: DbSession) -> CaseDetail:
    case = _load_case(db, case_id)
    if sum(link.is_pm for link in body) > 1:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "A case has at most one PM")
    contact_ids = {link.contact_id for link in body}
    contacts = {contact.id: contact for contact in db.scalars(select(Contact).where(Contact.id.in_(contact_ids)))}
    if set(contacts) != contact_ids:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown contact")
    if any(contact.client_id != case.client_id for contact in contacts.values()):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Contacts must belong to the case's client")
    case.contacts.clear()
    db.flush()
    for link in body:
        case.contacts.append(CaseContact(contact_id=link.contact_id, is_pm=link.is_pm))
    log_activity(db, case, user, "Client contacts updated", ", ".join(contacts[link.contact_id].name for link in body) or "None.")
    db.commit()
    return _detail(db, _load_case(db, case_id))
