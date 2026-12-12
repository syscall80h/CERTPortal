from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditEvent, User


def record(db: Session, event: str, actor: User | None, ip: str | None = None, **detail: Any) -> None:
    """Append an audit event. The caller commits."""
    db.add(
        AuditEvent(
            event=event,
            actor_id=actor.id if actor else None,
            actor_label=actor.username if actor else "anonymous",
            detail=detail,
            ip=ip,
        )
    )
