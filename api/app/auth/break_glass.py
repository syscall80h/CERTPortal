from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import User
from app.security.passwords import MIN_BREAK_GLASS_LENGTH, hash_password, verify_password
from app.security.sessions import end_all_sessions, now

BREAK_GLASS_USERNAME = "break-glass"


class BreakGlassLocked(Exception):
    pass


def get_account(db: Session) -> User | None:
    return db.scalar(select(User).where(User.username == BREAK_GLASS_USERNAME, User.auth_source == "local"))


def set_password(db: Session, password: str) -> User:
    if len(password) < MIN_BREAK_GLASS_LENGTH:
        raise ValueError(f"The break-glass password must be at least {MIN_BREAK_GLASS_LENGTH} characters.")
    account = get_account(db)
    if account is None:
        account = User(
            username=BREAK_GLASS_USERNAME,
            display_name="Break-glass account",
            role="admin",
            auth_source="local",
            avatar_color="neutral",
        )
        db.add(account)
        db.flush()
    else:
        end_all_sessions(db, account.id)
    account.password_hash = hash_password(password)
    account.failed_logins = 0
    account.locked_until = None
    account.is_active = True
    return account


def check_password(db: Session, password: str) -> User | None:
    """Returns the account on success. Raises BreakGlassLocked while locked out. The caller commits."""
    settings = get_settings()
    account = get_account(db)
    if account is not None and account.locked_until and account.locked_until > now():
        raise BreakGlassLocked()

    ok = verify_password(account.password_hash if account else None, password)
    if account is None:
        return None
    if ok and account.is_active:
        account.failed_logins = 0
        account.locked_until = None
        return account

    account.failed_logins += 1
    if account.failed_logins >= settings.break_glass_lockout_attempts:
        account.locked_until = now() + timedelta(minutes=settings.break_glass_lockout_minutes)
        account.failed_logins = 0
    return None
