from datetime import datetime

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import Field
from sqlalchemy import select

from app.models import User
from app.schemas import ApiModel
from app.security.deps import CurrentUser, DbSession, LeadUser, client_ip
from app.security.sessions import end_all_sessions
from app.services import audit

router = APIRouter(prefix="/members", tags=["members"])

AVATAR_COLORS = ("blue", "purple", "amber", "teal", "neutral", "green", "red")


class MemberOut(ApiModel):
    id: int
    username: str
    display_name: str
    email: str | None
    job_title: str | None
    avatar_color: str
    role: str
    is_active: bool
    planning_order: int
    last_login_at: datetime | None


class MemberCreate(ApiModel):
    username: str = Field(min_length=1, max_length=128)
    display_name: str = Field(min_length=1, max_length=200)
    email: str | None = Field(default=None, max_length=320)
    job_title: str | None = Field(default=None, max_length=120)
    avatar_color: str = "blue"


class MemberUpdate(ApiModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=200)
    email: str | None = Field(default=None, max_length=320)
    job_title: str | None = Field(default=None, max_length=120)
    avatar_color: str | None = None
    is_active: bool | None = None
    planning_order: int | None = None


def _check_color(color: str | None) -> None:
    if color is not None and color not in AVATAR_COLORS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Avatar colour must be one of {', '.join(AVATAR_COLORS)}")


def team_members_query():
    """Team members are directory users; the break-glass account is never one."""
    return select(User).where(User.auth_source == "ldap").order_by(User.planning_order, User.display_name)


@router.get("")
def list_members(_: CurrentUser, db: DbSession, include_inactive: bool = True) -> list[MemberOut]:
    query = team_members_query()
    if not include_inactive:
        query = query.where(User.is_active.is_(True))
    return [MemberOut.model_validate(user) for user in db.scalars(query)]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_member(body: MemberCreate, request: Request, actor: LeadUser, db: DbSession) -> MemberOut:
    """Adds a directory user before their first sign-in, so they can be planned and assigned."""
    _check_color(body.avatar_color)
    username = body.username.strip().lower()
    if db.scalar(select(User).where(User.username == username)):
        raise HTTPException(status.HTTP_409_CONFLICT, "A member with this username already exists")
    # Role stays read-only until the first sign-in recomputes it from the directory.
    user = User(
        username=username,
        display_name=body.display_name.strip(),
        email=body.email,
        job_title=body.job_title,
        avatar_color=body.avatar_color,
        role="viewer",
        auth_source="ldap",
    )
    db.add(user)
    db.flush()
    audit.record(db, "member.created", actor, client_ip(request), member=username)
    db.commit()
    return MemberOut.model_validate(user)


@router.patch("/{member_id}")
def update_member(member_id: int, body: MemberUpdate, request: Request, actor: LeadUser, db: DbSession) -> MemberOut:
    user = db.get(User, member_id)
    if user is None or user.auth_source != "ldap":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Member not found")
    _check_color(body.avatar_color)
    changes = body.model_dump(exclude_unset=True)
    if changes.get("is_active") is False and user.id == actor.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "You cannot deactivate your own account")
    for field, value in changes.items():
        setattr(user, field, value)
    if changes.get("is_active") is False:
        end_all_sessions(db, user.id)
    audit.record(db, "member.updated", actor, client_ip(request), member=user.username, fields=sorted(changes))
    db.commit()
    return MemberOut.model_validate(user)


class MemberOrder(ApiModel):
    member_ids: list[int] = Field(min_length=1)


@router.put("/order")
def reorder_members(body: MemberOrder, _: LeadUser, db: DbSession) -> list[MemberOut]:
    """Sets the column order of the planning: members are listed in the given order."""
    users = {user.id: user for user in db.scalars(team_members_query().where(User.id.in_(body.member_ids)))}
    if len(users) != len(set(body.member_ids)):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown member in the order")
    for index, member_id in enumerate(body.member_ids):
        users[member_id].planning_order = index
    db.commit()
    return [MemberOut.model_validate(user) for user in db.scalars(team_members_query())]
