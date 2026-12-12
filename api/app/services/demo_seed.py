"""Fictional demo data for local development (`certportal seed-demo`, CERTPORTAL_ENV=development only)."""

from datetime import UTC, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Case, CaseActivity, CaseContact, CaseMember, Client, Contact, PlanningTask, TaskType, TimeEntry, User
from app.services.holidays import is_holiday
from app.services.weighting import weigh

MEMBERS = [
    ("mferrand", "M. Ferrand", "DFIR team lead", "lead", "blue"),
    ("snadeau", "S. Nadeau", "Forensic analyst", "analyst", "purple"),
    ("jkerbrat", "J. Kerbrat", "Malware analyst", "analyst", "amber"),
    ("arenaud", "A. Renaud", "Forensic analyst", "analyst", "teal"),
    ("lmartin", "L. Martin", "Threat hunter", "analyst", "green"),
]

CLIENTS = {
    "Groupe Verdier": [("L. Baraut", "PM", "l.baraut@verdier.example"), ("P. Hamon", "CISO", "p.hamon@verdier.example")],
    "Axelia Santé": [("C. Morel", "PM", "c.morel@axelia.example")],
    "Norbail Industrie": [("E. Garnier", "IT manager", "e.garnier@norbail.example")],
}

CASES = [
    # codename, client, type, priority, status, step, budget, lead, analysts, days ago opened
    ("PALE HORIZON", "Groupe Verdier", "Ransomware", "P1", "ongoing", 1, 684, "mferrand", ["snadeau", "jkerbrat"], 9),
    ("COLD MERIDIAN", "Axelia Santé", "Exfiltration", "P1", "new", 0, 160, "snadeau", ["arenaud"], 2),
    ("QUIET LANTERN", "Norbail Industrie", "BEC", "P2", "pending", 2, 120, "jkerbrat", [], 14),
    ("IRON TIDE", "Groupe Verdier", "Intrusion", "P2", "cleaning", 4, 240, "arenaud", ["lmartin"], 30),
    ("SILVER WAKE", "Axelia Santé", "Phishing", "P3", "billing", 5, 40, "lmartin", [], 45),
]

# (days ago, start, end) for each case's lead and first analyst
SHIFTS = [(1, "09:00", "12:30"), (1, "14:00", "19:30"), (2, "21:00", "01:00"), (4, "08:30", "17:00"), (6, "10:00", "13:00")]


def seed(db: Session) -> None:
    if db.scalar(select(Case.id).limit(1)) is not None:
        raise RuntimeError("The database already holds cases; demo data is only loaded into an empty database.")
    tz = ZoneInfo(get_settings().timezone)
    today = datetime.now(tz).date()

    users: dict[str, User] = {}
    for order, (username, name, title, role, color) in enumerate(MEMBERS):
        user = db.scalar(select(User).where(User.username == username)) or User(username=username, auth_source="ldap")
        user.display_name, user.job_title, user.role, user.avatar_color, user.planning_order = name, title, role, color, order
        db.add(user)
        users[username] = user

    clients: dict[str, Client] = {}
    for name, contacts in CLIENTS.items():
        client = Client(name=name)
        client.contacts = [Contact(name=c_name, title=c_title, email=email) for c_name, c_title, email in contacts]
        db.add(client)
        clients[name] = client
    db.flush()

    for codename, client_name, kind, priority, status, step, budget, lead, analysts, opened_days in CASES:
        client = clients[client_name]
        opened = today - timedelta(days=opened_days)
        case = Case(
            codename=codename,
            client_id=client.id,
            incident_type=kind,
            priority=priority,
            status=status,
            step_index=step,
            hours_budget=Decimal(budget),
            contract_label=f"Framework contract · {budget}h",
            billing_label="Monthly",
            drps_tags=["Forensic"],
            opened_on=opened,
            closed_at=datetime.now(UTC) - timedelta(days=2) if status == "billing" else None,
            rtir_ticket_id=str(4800 + opened_days),
        )
        case.members = [CaseMember(user_id=users[lead].id, is_lead=True, case_role="Lead")] + [
            CaseMember(user_id=users[name].id, is_lead=False, case_role="Forensic") for name in analysts
        ]
        case.contacts = [CaseContact(contact_id=client.contacts[0].id, is_pm=True)]
        db.add(case)
        db.flush()
        db.add(CaseActivity(case_id=case.id, actor_label="CERTPortal", title="Case opened", body=f"{kind} for {client_name}."))

        for worker in [lead, *analysts[:1]]:
            for days_ago, start, end in SHIFTS:
                day = today - timedelta(days=days_ago + (len(worker) % 2))
                if day < opened:
                    continue
                started = datetime.combine(day, time.fromisoformat(start), tz)
                ended = datetime.combine(day, time.fromisoformat(end), tz)
                if ended <= started:
                    ended += timedelta(days=1)
                overlap = db.scalar(
                    select(TimeEntry.id).where(
                        TimeEntry.user_id == users[worker].id, TimeEntry.started_at < ended, TimeEntry.ended_at > started
                    )
                )
                if overlap:
                    continue
                weighted = weigh(started, ended, tz)
                db.add(
                    TimeEntry(
                        case_id=case.id,
                        user_id=users[worker].id,
                        started_at=started,
                        ended_at=ended,
                        raw_minutes=weighted.raw_minutes,
                        weighted_hours=weighted.weighted_hours,
                        comment="Analysis",
                    )
                )
                db.flush()

    seed_planning(db, today)


# Weekly pattern per member, Monday to Friday, by task type key.
PLANNING_PATTERN = {
    "mferrand": ["coordination"] * 5,
    "snadeau": ["incident", "incident", "irp", "irp", "incident"],
    "jkerbrat": ["on-call", "on-call", "on-call", "incident", "incident"],
    "arenaud": ["threat-hunt", "threat-hunt", "incident", "training", "leave"],
    "lmartin": ["triage", "triage", "incident", "incident", "irp"],
}


def seed_planning(db: Session, today) -> None:
    types = {task_type.key: task_type for task_type in db.scalars(select(TaskType)) if task_type.key}
    users = {user.username: user for user in db.scalars(select(User).where(User.username.in_(PLANNING_PATTERN)))}
    monday = today - timedelta(days=today.weekday())
    for week in range(-3, 4):
        for weekday in range(5):
            day = monday + timedelta(weeks=week, days=weekday)
            if is_holiday(day):
                continue
            for username, pattern in PLANNING_PATTERN.items():
                task_type = types.get(pattern[weekday])
                if task_type is None:
                    continue
                # Later weeks are still tentative.
                db.add(PlanningTask(user_id=users[username].id, day=day, task_type_id=task_type.id, confirmed=week < 2))
