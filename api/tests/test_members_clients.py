from app.models import User

from tests.conftest import make_user


def test_members_exclude_break_glass(as_role, db):
    db.add(User(username="break-glass", display_name="Break-glass", role="admin", auth_source="local"))
    db.commit()
    client = as_role("analyst", "alice")
    usernames = [member["username"] for member in client.get("/api/members").json()]
    assert usernames == ["alice"]


def test_lead_adds_member_before_first_login(as_role):
    client = as_role("lead")
    response = client.post("/api/members", json={"username": "Carol", "displayName": "Carol Diaz", "jobTitle": "Malware analyst"})
    assert response.status_code == 201
    assert response.json()["username"] == "carol"
    assert response.json()["role"] == "viewer"
    assert client.post("/api/members", json={"username": "carol", "displayName": "Again"}).status_code == 409


def test_analyst_cannot_manage_members(as_role):
    client = as_role("analyst")
    assert client.post("/api/members", json={"username": "x", "displayName": "X"}).status_code == 403


def test_deactivating_a_member_closes_their_sessions(as_role, db):
    from app.security.sessions import create_session

    bob = make_user(db, "bob")
    create_session(db, bob, None)
    db.commit()
    client = as_role("lead")
    response = client.patch(f"/api/members/{bob.id}", json={"isActive": False})
    assert response.status_code == 200
    db.expire_all()
    assert db.get(User, bob.id).sessions == []


def test_lead_cannot_deactivate_self(as_role):
    client = as_role("lead")
    assert client.patch(f"/api/members/{client.user.id}", json={"isActive": False}).status_code == 409


def test_invalid_avatar_colour(as_role):
    client = as_role("lead")
    assert client.patch(f"/api/members/{client.user.id}", json={"avatarColor": "hotpink"}).status_code == 422


def test_clients_and_contacts(as_role):
    client = as_role("lead")
    verdier = client.post("/api/clients", json={"name": "Groupe Verdier"}).json()
    assert client.post("/api/clients", json={"name": "groupe verdier"}).status_code == 409
    contact = client.post("/api/contacts", json={"clientId": verdier["id"], "name": "Lea Baraut", "title": "PM"})
    assert contact.status_code == 201
    listed = client.get("/api/clients").json()
    assert listed[0]["contacts"][0]["name"] == "Lea Baraut"


def test_viewer_is_read_only(as_role):
    client = as_role("viewer")
    assert client.get("/api/clients").status_code == 200
    assert client.post("/api/clients", json={"name": "Nope"}).status_code == 403
