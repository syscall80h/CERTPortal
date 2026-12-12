import pytest

from app.models import Client, Contact

from tests.conftest import make_user


@pytest.fixture
def verdier(db):
    client = Client(name="Groupe Verdier")
    db.add(client)
    db.commit()
    return client


def new_case(client, verdier, **fields):
    body = {"clientId": verdier.id, "incidentType": "Ransomware", "priority": "P1", "hoursBudget": 160, **fields}
    response = client.post("/api/cases", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_case_generates_reference_and_codename(as_role, verdier):
    case = new_case(as_role("lead"), verdier)
    assert case["reference"] == "INC-0001"
    assert len(case["codename"].split()) == 2
    assert case["status"] == "new"
    assert case["activity"][0]["title"] == "Case opened"


def test_analyst_who_opens_a_case_joins_it(as_role, verdier):
    case = new_case(as_role("analyst", "alice"), verdier)
    assert [member["displayName"] for member in case["team"]] == ["Alice"]


def test_duplicate_codename_conflicts(as_role, verdier):
    client = as_role("lead")
    new_case(client, verdier, codename="pale horizon")
    body = {"clientId": verdier.id, "incidentType": "BEC", "codename": "PALE HORIZON"}
    assert client.post("/api/cases", json=body).status_code == 409


def test_status_and_step_changes_are_logged(as_role, verdier):
    client = as_role("lead")
    case = new_case(client, verdier)
    updated = client.patch(f"/api/cases/{case['id']}", json={"status": "ongoing", "stepIndex": 1}).json()
    titles = [entry["title"] for entry in updated["activity"]]
    assert "Status: Ongoing" in titles
    assert "Step: Analysis" in titles

    closed = client.patch(f"/api/cases/{case['id']}", json={"status": "billing"}).json()
    assert closed["closedAt"] is not None
    reopened = client.patch(f"/api/cases/{case['id']}", json={"status": "ongoing"}).json()
    assert reopened["closedAt"] is None


def test_step_out_of_range_is_rejected(as_role, verdier):
    client = as_role("lead")
    case = new_case(client, verdier)
    assert client.patch(f"/api/cases/{case['id']}", json={"stepIndex": 6}).status_code == 422


def test_analyst_edits_only_their_cases(as_role, verdier, db):
    lead_client = as_role("lead")
    case = new_case(lead_client, verdier)
    alice = make_user(db, "alice")
    from tests.conftest import sign_in

    sign_in(lead_client, db, alice)
    assert lead_client.patch(f"/api/cases/{case['id']}", json={"status": "ongoing"}).status_code == 403


def test_team_assignment(as_role, verdier, db):
    client = as_role("lead")
    case = new_case(client, verdier)
    mila = make_user(db, "mila", display_name="M. Ferrand")
    sam = make_user(db, "sam", display_name="S. Nadeau")

    body = {"leadId": mila.id, "analysts": [{"userId": sam.id, "caseRole": "Forensic"}, {"userId": mila.id, "caseRole": "dup"}]}
    updated = client.put(f"/api/cases/{case['id']}/team", json=body).json()
    assert updated["lead"]["name"] == "M. Ferrand"
    assert [(m["displayName"], m["isLead"], m["caseRole"]) for m in updated["team"]] == [
        ("M. Ferrand", True, "Lead"),
        ("S. Nadeau", False, "Forensic"),
    ]
    assert updated["activity"][0]["title"] == "Lead reassigned"

    # Now Sam (analyst member) may edit the case.
    from tests.conftest import sign_in

    sign_in(client, db, sam)
    assert client.patch(f"/api/cases/{case['id']}", json={"stepIndex": 2}).status_code == 200
    assert client.put(f"/api/cases/{case['id']}/team", json=body).status_code == 403


def test_inactive_member_cannot_be_newly_assigned(as_role, verdier, db):
    client = as_role("lead")
    case = new_case(client, verdier)
    gone = make_user(db, "gone", is_active=False)
    response = client.put(f"/api/cases/{case['id']}/team", json={"leadId": gone.id, "analysts": []})
    assert response.status_code == 422


def test_case_contacts_and_pm(as_role, verdier, db):
    client = as_role("lead")
    case = new_case(client, verdier)
    lea = Contact(client_id=verdier.id, name="L. Baraut", title="PM")
    other_client = Client(name="Other")
    db.add_all([lea, other_client])
    db.flush()
    outsider = Contact(client_id=other_client.id, name="Outsider")
    db.add(outsider)
    db.commit()

    updated = client.put(f"/api/cases/{case['id']}/contacts", json=[{"contactId": lea.id, "isPm": True}]).json()
    assert updated["projectManager"] == "L. Baraut"
    assert client.put(f"/api/cases/{case['id']}/contacts", json=[{"contactId": outsider.id}]).status_code == 422


def test_list_cases_latest_activity_first(as_role, verdier):
    client = as_role("lead")
    first = new_case(client, verdier)
    second = new_case(client, verdier)
    client.patch(f"/api/cases/{first['id']}", json={"priority": "P3"})
    assert [case["id"] for case in client.get("/api/cases").json()] == [first["id"], second["id"]]
