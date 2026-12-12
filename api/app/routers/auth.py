from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select

from app.auth import break_glass
from app.auth.ldap import ConnectionFactory, DirectoryUnavailable, InvalidCredentials, NoRoleGroup, authenticate
from app.config import get_settings
from app.models import User, UserSession
from app.schemas import ApiModel
from app.security.deps import DbSession, client_ip, current_session
from app.security.sessions import COOKIE_NAME, create_session, end_session, now
from app.services import audit

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(ApiModel):
    username: str
    password: str


class BreakGlassRequest(ApiModel):
    password: str


class SessionUser(ApiModel):
    id: int
    username: str
    display_name: str
    email: str | None
    role: str
    is_break_glass: bool
    last_login_at: datetime | None


class SessionInfo(ApiModel):
    user: SessionUser
    csrf_token: str


def ldap_connection_factory() -> ConnectionFactory | None:
    """Overridden in tests with an in-memory directory."""
    return None


def _start_session(db: DbSession, response: Response, user: User, ip: str | None) -> SessionInfo:
    settings = get_settings()
    token, session = create_session(db, user, ip)
    user.last_login_at = now()
    db.commit()
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=settings.session_max_hours * 3600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/api",
    )
    return SessionInfo(user=SessionUser.model_validate(user), csrf_token=session.csrf_token)


GENERIC_FAILURE = "Invalid username or password"


@router.post("/login")
def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    db: DbSession,
    factory: Annotated[ConnectionFactory | None, Depends(ldap_connection_factory)],
) -> SessionInfo:
    ip = client_ip(request)
    username = body.username.strip().lower()
    if username == break_glass.BREAK_GLASS_USERNAME:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, GENERIC_FAILURE)
    try:
        directory_user = authenticate(get_settings(), username, body.password, factory)
    except DirectoryUnavailable:
        audit.record(db, "auth.ldap_unavailable", None, ip, username=username)
        db.commit()
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The directory is unreachable. Use the break-glass account if this persists.")
    except InvalidCredentials:
        audit.record(db, "auth.login_failed", None, ip, username=username)
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, GENERIC_FAILURE)
    except NoRoleGroup:
        audit.record(db, "auth.login_denied", None, ip, username=username, reason="no role group")
        db.commit()
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Your account is not in any CERTPortal group")

    user = db.scalar(select(User).where(User.username == directory_user.username))
    if user is None:
        user = User(username=directory_user.username, auth_source="ldap", display_name=directory_user.display_name)
        db.add(user)
    elif user.auth_source != "ldap" or not user.is_active:
        audit.record(db, "auth.login_denied", user, ip, reason="inactive account")
        db.commit()
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account is disabled in CERTPortal")
    # The directory is the source of truth for identity and role.
    user.display_name = directory_user.display_name
    user.email = directory_user.email
    user.role = directory_user.role
    db.flush()
    audit.record(db, "auth.login", user, ip, role=user.role)
    return _start_session(db, response, user, ip)


@router.post("/break-glass")
def break_glass_login(body: BreakGlassRequest, request: Request, response: Response, db: DbSession) -> SessionInfo:
    ip = client_ip(request)
    try:
        account = break_glass.check_password(db, body.password)
    except break_glass.BreakGlassLocked:
        audit.record(db, "auth.break_glass_locked", None, ip)
        db.commit()
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many failed attempts. Try again later.")
    if account is None:
        audit.record(db, "auth.break_glass_failed", None, ip)
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid password")
    audit.record(db, "auth.break_glass_login", account, ip)
    return _start_session(db, response, account, ip)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: DbSession, session: Annotated[UserSession, Depends(current_session)]) -> None:
    audit.record(db, "auth.logout", session.user, client_ip(request))
    end_session(db, request.cookies[COOKIE_NAME])
    db.commit()
    response.delete_cookie(COOKIE_NAME, path="/api")


@router.get("/me")
def me(session: Annotated[UserSession, Depends(current_session)]) -> SessionInfo:
    return SessionInfo(user=SessionUser.model_validate(session.user), csrf_token=session.csrf_token)
