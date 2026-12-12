import pytest

from app.models import Case, Client

from tests.conftest import make_user, sign_in


@pytest.fixture
def case(db):
    client = Client(name="Groupe Verdier")
    db.add(client)
    db.flush()
    case = Case(codename="PALE HORIZON", client_id=client.id, incident_type="Ransomware", hours_budget=100)
    db.add(case)
    db.commit()
    return case


def entry(case, **fields):
    return {"caseId": case.id, "day": "2026-12-09", "start": "17:00", "end": "19:00", **fields}


def test_preview_weights_a_range(as_role):
    client = as_role("analyst")
    response = client.post("/api/time-entries/preview", json={"day": "2026-12-09", "start": "20:00", "end": "22:00"})
    assert response.json()["hoursWeighted"] == 2.7
    assert response.json()["breakdown"] == {"1.2": 60, "1.5": 60}


def test_range_crossing_midnight(as_role, case):
    client = as_role("analyst")
    created = client.post("/api/time-entries", json=entry(case, start="23:00", end="01:00"))
    assert created.status_code == 201
    body = created.json()
    assert body["rawMinutes"] == 120
    assert body["hoursWeighted"] == 3.0
    assert (body["day"], body["start"], body["end"]) == ("2026-12-09", "23:00", "01:00")


def test_logged_hours_consume_the_case_budget(as_role, case):
    client = as_role("analyst", "alice")
    client.post("/api/time-entries", json=entry(case))
    detail = client.get(f"/api/cases/{case.id}").json()
    assert detail["hoursRaw"] == 2.0
    assert detail["hoursWeighted"] == 2.2
    assert detail["dailyHours"] == [{"day": "2026-12-09", "hoursWeighted": 2.2}]
    assert detail["activity"][0]["title"] == "Hours logged"


def test_overlapping_entries_are_rejected(as_role, case):
    client = as_role("analyst")
    assert client.post("/api/time-entries", json=entry(case)).status_code == 201
    clash = client.post("/api/time-entries", json=entry(case, start="18:30", end="20:00"))
    assert clash.status_code == 409
    assert client.post("/api/time-entries", json=entry(case, start="19:00", end="20:00")).status_code == 201


def test_same_start_and_end_is_rejected(as_role, case):
    client = as_role("analyst")
    assert client.post("/api/time-entries", json=entry(case, start="10:00", end="10:00")).status_code == 422


def test_analyst_logs_only_for_self_lead_for_anyone(as_role, case, db):
    bob = make_user(db, "bob")
    client = as_role("analyst", "alice")
    assert client.post("/api/time-entries", json=entry(case, userId=bob.id)).status_code == 403

    lead = make_user(db, "lead", role="lead")
    sign_in(client, db, lead)
    created = client.post("/api/time-entries", json=entry(case, userId=bob.id))
    assert created.status_code == 201
    assert created.json()["userName"] == "Bob"


def test_update_and_delete_own_entry(as_role, case):
    client = as_role("analyst")
    created = client.post("/api/time-entries", json=entry(case)).json()
    updated = client.put(f"/api/time-entries/{created['id']}", json=entry(case, start="09:00", end="12:00", comment="Triage"))
    assert updated.json()["hoursWeighted"] == 3.0
    assert client.delete(f"/api/time-entries/{created['id']}").status_code == 204
    assert client.get("/api/time-entries").json() == []


def test_viewer_cannot_log(as_role, case):
    client = as_role("viewer")
    assert client.post("/api/time-entries", json=entry(case)).status_code == 403


def test_list_filters(as_role, case):
    client = as_role("analyst")
    client.post("/api/time-entries", json=entry(case))
    client.post("/api/time-entries", json=entry(case, day="2026-12-10"))
    listed = client.get("/api/time-entries", params={"userId": client.user.id, "from": "2026-12-10", "to": "2026-12-10"}).json()
    assert [item["day"] for item in listed] == ["2026-12-10"]
