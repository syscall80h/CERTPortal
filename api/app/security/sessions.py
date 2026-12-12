import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import User, UserSession

COOKIE_NAME = "certportal_session"
CSRF_HEADER = "X-CSRF-Token"


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def now() -> datetime:
    return datetime.now(UTC)


def create_session(db: Session, user: User, ip: str | None) -> tuple[str, UserSession]:
    """Returns the raw token (for the cookie) and the stored session."""
    settings = get_settings()
    token = secrets.token_urlsafe(32)
    current = now()
    session = UserSession(
        token_hash=_hash(token),
        csrf_token=secrets.token_urlsafe(24),
        user_id=user.id,
        created_at=current,
        last_seen_at=current,
        expires_at=current + timedelta(hours=settings.session_max_hours),
        ip=ip,
    )
    db.add(session)
    return token, session


def resolve_session(db: Session, token: str) -> UserSession | None:
    """Finds a live session and slides its idle timeout. Expired sessions are deleted."""
    settings = get_settings()
    session = db.scalar(select(UserSession).where(UserSession.token_hash == _hash(token)))
    if session is None:
        return None
    current = now()
    idle_limit = session.last_seen_at + timedelta(hours=settings.session_idle_hours)
    if current >= session.expires_at or current >= idle_limit or not session.user.is_active:
        db.delete(session)
        db.commit()
        return None
    session.last_seen_at = current
    db.commit()
    return session


def end_session(db: Session, token: str) -> None:
    db.execute(delete(UserSession).where(UserSession.token_hash == _hash(token)))


def end_all_sessions(db: Session, user_id: int) -> None:
    db.execute(delete(UserSession).where(UserSession.user_id == user_id))
