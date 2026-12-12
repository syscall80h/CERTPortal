"""Request dependencies: the signed-in user, CSRF and role checks."""

import secrets
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User, UserSession
from app.security.sessions import COOKIE_NAME, CSRF_HEADER, resolve_session

ROLE_RANK = {"viewer": 0, "analyst": 1, "lead": 2, "admin": 3}
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

DbSession = Annotated[Session, Depends(get_db)]


def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def current_session(request: Request, db: DbSession) -> UserSession:
    token = request.cookies.get(COOKIE_NAME)
    session = resolve_session(db, token) if token else None
    if session is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in")
    if request.method in UNSAFE_METHODS:
        sent = request.headers.get(CSRF_HEADER, "")
        if not secrets.compare_digest(sent, session.csrf_token):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Missing or invalid CSRF token")
    return session


def current_user(session: Annotated[UserSession, Depends(current_session)]) -> User:
    return session.user


CurrentUser = Annotated[User, Depends(current_user)]


def has_role(user: User, minimum: str) -> bool:
    return ROLE_RANK[user.role] >= ROLE_RANK[minimum]


def require_role(minimum: str) -> Callable[[User], User]:
    def check(user: CurrentUser) -> User:
        if not has_role(user, minimum):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Your role does not allow this action")
        return user

    return check


AnalystUser = Annotated[User, Depends(require_role("analyst"))]
LeadUser = Annotated[User, Depends(require_role("lead"))]
AdminUser = Annotated[User, Depends(require_role("admin"))]
