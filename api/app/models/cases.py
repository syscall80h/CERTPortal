from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    ARRAY,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.people import Client, Contact
from app.models.users import User

CASE_STATUSES = ("new", "ongoing", "pending", "cleaning", "billing")
PRIORITIES = ("P1", "P2", "P3")


class Case(Base):
    __tablename__ = "cases"

    id: Mapped[int] = mapped_column(primary_key=True)
    codename: Mapped[str] = mapped_column(String(80), unique=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), index=True)
    incident_type: Mapped[str] = mapped_column(String(120))
    priority: Mapped[str] = mapped_column(String(2), default="P2")
    status: Mapped[str] = mapped_column(String(16), default="new", index=True)
    step_index: Mapped[int] = mapped_column(Integer, default=0)
    analysis_task_index: Mapped[int] = mapped_column(Integer, default=0)
    contract_label: Mapped[str] = mapped_column(String(200), default="")
    hours_budget: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal(0))
    billing_label: Mapped[str] = mapped_column(String(200), default="")
    drps_tags: Mapped[list[str]] = mapped_column(ARRAY(String(60)), default=list)
    rtir_ticket_id: Mapped[str | None] = mapped_column(String(64))
    iris_case_id: Mapped[str | None] = mapped_column(String(64))
    opened_on: Mapped[date] = mapped_column(Date, server_default=func.current_date())
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_activity_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    client: Mapped[Client] = relationship()
    members: Mapped[list["CaseMember"]] = relationship(back_populates="case", cascade="all, delete-orphan")
    contacts: Mapped[list["CaseContact"]] = relationship(back_populates="case", cascade="all, delete-orphan")

    @property
    def reference(self) -> str:
        return f"INC-{self.id:04d}"


class CaseMember(Base):
    __tablename__ = "case_members"
    __table_args__ = (
        # A case has at most one lead.
        Index("uq_case_members_one_lead", "case_id", unique=True, postgresql_where=text("is_lead")),
    )

    case_id: Mapped[int] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True, index=True)
    is_lead: Mapped[bool] = mapped_column(Boolean, default=False)
    case_role: Mapped[str] = mapped_column(String(120), default="")

    case: Mapped[Case] = relationship(back_populates="members")
    user: Mapped[User] = relationship()


class CaseContact(Base):
    __tablename__ = "case_contacts"

    case_id: Mapped[int] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), primary_key=True)
    contact_id: Mapped[int] = mapped_column(ForeignKey("contacts.id", ondelete="CASCADE"), primary_key=True)
    is_pm: Mapped[bool] = mapped_column(Boolean, default=False)

    case: Mapped[Case] = relationship(back_populates="contacts")
    contact: Mapped[Contact] = relationship()


class CaseActivity(Base):
    __tablename__ = "case_activity"

    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    actor_label: Mapped[str] = mapped_column(String(200))
    # info | success | warn | danger
    tone: Mapped[str] = mapped_column(String(16), default="info")
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text, default="")
