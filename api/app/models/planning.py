from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

# Keys the app relies on for the weekly rotation and the availability figure.
SYSTEM_TASK_KEYS = ("incident", "on-call", "coordination", "triage")


class TaskType(Base):
    __tablename__ = "task_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str | None] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    short_label: Mapped[str] = mapped_column(String(4))
    color: Mapped[str] = mapped_column(String(32))
    tentative_color: Mapped[str | None] = mapped_column(String(32))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class PlanningTask(Base):
    """What one team member does on one weekday. One task per member per day."""

    __tablename__ = "planning_tasks"
    __table_args__ = (UniqueConstraint("user_id", "day", name="uq_planning_tasks_user_day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    day: Mapped[date] = mapped_column(Date, index=True)
    task_type_id: Mapped[int] = mapped_column(ForeignKey("task_types.id"))
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    note: Mapped[str] = mapped_column(String(200), default="")
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    task_type: Mapped[TaskType] = relationship()
