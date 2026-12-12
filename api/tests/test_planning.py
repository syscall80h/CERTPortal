from datetime import date

import pytest

from app.models import PlanningTask, TaskType

from tests.conftest import SEEDED_TASK_TYPES, make_user, sign_in

MONDAY = "2026-12-14"
TUESDAY = "2026-12-15"


def test_migrations_seed_the_default_task_types():
    assert SEEDED_TASK_TYPES == ["incident", "threat-hunt", "irp", "on-call", "coordination", "triage", "training", "leave"]


@pytest.fixture
def types(db):
    incident = TaskType(key="incident", name="Incident", short_label="INC", color="red")
    irp = TaskType(key="irp", name="IRP", short_label="IRP", color="navy", tentative_color="sky")
    retired = TaskType(name="Old", short_label="OLD", color="grey", is_active=False)
    db.add_all([incident, irp, retired])
    db.commit()
    return {"incident": incident, "irp": irp, "retired": retired}


def cells(*pairs):
    return [{"userId": user_id, "day": day} for user_id, day in pairs]


def test_planning_lists_active_members_in_order_and_holidays(as_role, db):
    client = as_role("viewer", "zoe")
    make_user(db, "bob", planning_order=0)
    make_user(db, "gone", is_active=False)
    body = client.get("/api/planning", params={"year": 2026}).json()
    # Viewers are team members too (directory users); the inactive one is hidden.
    assert [member["displayName"] for member in body["members"]] == ["Bob", "Zoe"]
    assert {"day": "2026-12-25", "name": "Christmas Day"} in body["holidays"]


def test_lead_plans_a_range_and_confirms(as_role, db, types):
    client = as_role("lead")
    bob = make_user(db, "bob")
    response = client.put(
        "/api/planning/cells",
        json={"cells": cells((bob.id, MONDAY), (bob.id, TUESDAY)), "taskTypeId": types["irp"].id, "note": "Client X"},
    )
    assert response.status_code == 200
    assert [(task["day"], task["confirmed"]) for task in response.json()] == [(MONDAY, False), (TUESDAY, False)]

    confirmed = client.post("/api/planning/confirm", json={"cells": cells((bob.id, MONDAY))}).json()
    assert confirmed[0]["confirmed"] is True

    tasks = client.get("/api/planning", params={"year": 2026}).json()["tasks"]
    assert {(task["day"], task["confirmed"], task["note"]) for task in tasks} == {(MONDAY, True, "Client X"), (TUESDAY, False, "Client X")}


def test_one_task_per_member_per_day(as_role, db, types):
    client = as_role("lead")
    bob = make_user(db, "bob")
    client.put("/api/planning/cells", json={"cells": cells((bob.id, MONDAY)), "taskTypeId": types["irp"].id})
    client.put("/api/planning/cells", json={"cells": cells((bob.id, MONDAY)), "taskTypeId": types["incident"].id})
    tasks = db.query(PlanningTask).all()
    assert len(tasks) == 1
    assert tasks[0].task_type_id == types["incident"].id


def test_analyst_plans_own_column_tentatively(as_role, db, types):
    client = as_role("analyst", "alice")
    me = client.user.id
    bob = make_user(db, "bob")

    assert client.put("/api/planning/cells", json={"cells": cells((me, MONDAY)), "taskTypeId": types["irp"].id}).status_code == 200
    assert client.put("/api/planning/cells", json={"cells": cells((bob.id, MONDAY)), "taskTypeId": types["irp"].id}).status_code == 403
    assert (
        client.put("/api/planning/cells", json={"cells": cells((me, TUESDAY)), "taskTypeId": types["irp"].id, "confirmed": True}).status_code
        == 403
    )
    assert client.post("/api/planning/confirm", json={"cells": cells((me, MONDAY))}).status_code == 403


def test_analyst_cannot_touch_a_confirmed_day(as_role, db, types):
    client = as_role("analyst", "alice")
    me = client.user.id
    db.add(PlanningTask(user_id=me, day=date(2026, 12, 14), task_type_id=types["incident"].id, confirmed=True))
    db.commit()
    assert client.put("/api/planning/cells", json={"cells": cells((me, MONDAY)), "taskTypeId": types["irp"].id}).status_code == 403
    assert client.post("/api/planning/clear", json={"cells": cells((me, MONDAY))}).status_code == 403

    lead = make_user(db, "lead", role="lead")
    sign_in(client, db, lead)
    assert client.post("/api/planning/clear", json={"cells": cells((me, MONDAY))}).status_code == 204
    assert db.query(PlanningTask).count() == 0


@pytest.mark.parametrize(("day", "reason"), [("2026-12-12", "weekend"), ("2026-12-25", "holiday")])
def test_weekends_and_holidays_cannot_be_planned(as_role, types, day, reason):
    client = as_role("lead")
    response = client.put("/api/planning/cells", json={"cells": cells((client.user.id, day)), "taskTypeId": types["incident"].id})
    assert response.status_code == 422
    assert reason in response.json()["detail"]


def test_inactive_type_or_member_is_rejected(as_role, db, types):
    client = as_role("lead")
    gone = make_user(db, "gone", is_active=False)
    assert client.put("/api/planning/cells", json={"cells": cells((client.user.id, MONDAY)), "taskTypeId": types["retired"].id}).status_code == 422
    assert client.put("/api/planning/cells", json={"cells": cells((gone.id, MONDAY)), "taskTypeId": types["incident"].id}).status_code == 422


def test_admin_manages_task_types(as_role):
    client = as_role("admin")
    created = client.post("/api/task-types", json={"name": "Audit", "shortLabel": "AUD", "color": "pink"})
    assert created.status_code == 201
    assert client.post("/api/task-types", json={"name": "Bad", "shortLabel": "BAD", "color": "#ff0000"}).status_code == 422
    assert client.post("/api/task-types", json={"name": "Long", "shortLabel": "LONGER", "color": "red"}).status_code == 422
    updated = client.put(f"/api/task-types/{created.json()['id']}", json={"name": "Audit", "shortLabel": "AUD", "color": "pink", "isActive": False})
    assert updated.json()["isActive"] is False


def test_only_admins_manage_task_types(as_role):
    client = as_role("lead")
    assert client.post("/api/task-types", json={"name": "X", "shortLabel": "X", "color": "red"}).status_code == 403


def test_lead_reorders_planning_columns(as_role, db):
    client = as_role("lead", "lead")
    bob = make_user(db, "bob")
    response = client.put("/api/members/order", json={"memberIds": [bob.id, client.user.id]})
    assert [member["username"] for member in response.json()] == ["bob", "lead"]
