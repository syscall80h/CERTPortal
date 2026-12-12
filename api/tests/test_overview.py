from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.models import Case, Client, PlanningTask, TaskType

from tests.conftest import make_user


def test_overview_figures(as_role, db):
    client = as_role("analyst", "alice")
    verdier = Client(name="Verdier")
    db.add(verdier)
    db.flush()
    db.add_all(
        [
            Case(codename="A B", client_id=verdier.id, incident_type="BEC", priority="P1", status="ongoing"),
            Case(codename="C D", client_id=verdier.id, incident_type="BEC", priority="P2", status="new"),
            Case(codename="E F", client_id=verdier.id, incident_type="BEC", priority="P1", status="billing", closed_at=datetime.now(ZoneInfo("UTC"))),
        ]
    )
    incident = TaskType(key="incident", name="Incident", short_label="INC", color="red")
    on_call = TaskType(key="on-call", name="On call", short_label="AST", color="violet")
    db.add_all([incident, on_call])
    db.flush()
    today = datetime.now(ZoneInfo("Europe/Paris")).date()
    monday = today - timedelta(days=today.weekday())
    bob = make_user(db, "bob")
    db.add_all(
        [
            PlanningTask(user_id=client.user.id, day=today, task_type_id=incident.id, confirmed=True),
            PlanningTask(user_id=bob.id, day=monday, task_type_id=on_call.id, confirmed=True),
        ]
    )
    db.commit()

    body = client.get("/api/overview").json()
    assert body["kpis"]["activeCases"] == 2
    assert body["kpis"]["p1Cases"] == 1
    assert body["kpis"]["teamSize"] == 2
    assert body["kpis"]["availableToday"] == 1
    assert len(body["weeklyHours"]) == 8
    assert [case["codename"] for case in body["closedCases"]] == ["E F"]
    assert body["rotation"] == [{"key": "on-call", "label": "On call", "members": ["Bob"]}]
