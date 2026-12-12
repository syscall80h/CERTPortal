import pytest
from ldap3 import MOCK_SYNC, OFFLINE_AD_2012_R2, Connection, Server

from app.config import get_settings
from app.models import AuditEvent, User
from app.routers.auth import ldap_connection_factory

GROUPS = "ou=groups,dc=cert,dc=test"
PEOPLE = "ou=people,dc=cert,dc=test"


@pytest.fixture
def directory(app):
    server = Server("mock-directory", get_info=OFFLINE_AD_2012_R2)
    setup = Connection(server, user="cn=setup", password="x", client_strategy=MOCK_SYNC)
    settings = get_settings()
    setup.strategy.add_entry(settings.ldap_bind_dn, {"objectClass": "person", "userPassword": settings.ldap_bind_password})

    def person(username: str, password: str, groups: list[str]) -> None:
        setup.strategy.add_entry(
            f"cn={username},{PEOPLE}",
            {
                "objectClass": "person",
                "sAMAccountName": username,
                "userPassword": password,
                "displayName": f"{username.title()} Analyst",
                "mail": f"{username}@cert.test",
                "memberOf": [f"cn={group},{GROUPS}" for group in groups],
            },
        )

    person("alice", "alice-password", ["dfir-analysts"])
    person("bob", "bob-password", ["dfir-analysts", "dfir-leads"])
    person("eve", "eve-password", ["finance"])

    def factory(user: str, password: str) -> Connection:
        return Connection(server, user=user, password=password, client_strategy=MOCK_SYNC)

    app.dependency_overrides[ldap_connection_factory] = lambda: factory
    return server


def test_ldap_login_creates_member_with_role_from_groups(client, directory, db):
    response = client.post("/api/auth/login", json={"username": "Alice", "password": "alice-password"})

    assert response.status_code == 200
    body = response.json()
    assert body["user"]["username"] == "alice"
    assert body["user"]["role"] == "analyst"
    assert body["user"]["isBreakGlass"] is False
    assert body["csrfToken"]
    assert "certportal_session" in response.cookies
    user = db.query(User).filter_by(username="alice").one()
    assert user.display_name == "Alice Analyst"
    assert user.password_hash is None


def test_highest_group_wins(client, directory):
    response = client.post("/api/auth/login", json={"username": "bob", "password": "bob-password"})
    assert response.json()["user"]["role"] == "lead"


def test_wrong_password_is_refused_and_audited(client, directory, db):
    response = client.post("/api/auth/login", json={"username": "alice", "password": "nope"})
    assert response.status_code == 401
    assert db.query(AuditEvent).filter_by(event="auth.login_failed").count() == 1


def test_empty_password_never_reaches_the_directory(client, directory):
    response = client.post("/api/auth/login", json={"username": "alice", "password": ""})
    assert response.status_code == 401


def test_user_without_group_is_denied(client, directory):
    response = client.post("/api/auth/login", json={"username": "eve", "password": "eve-password"})
    assert response.status_code == 403


def test_disabled_member_cannot_sign_in(client, directory, db):
    db.add(User(username="alice", display_name="Alice", role="analyst", auth_source="ldap", is_active=False))
    db.commit()
    response = client.post("/api/auth/login", json={"username": "alice", "password": "alice-password"})
    assert response.status_code == 403


def test_unreachable_directory_returns_503(client, app):
    def broken(user: str, password: str) -> Connection:
        return Connection(Server("ldap://127.0.0.1:1", connect_timeout=1), user=user, password=password, raise_exceptions=True)

    app.dependency_overrides[ldap_connection_factory] = lambda: broken
    response = client.post("/api/auth/login", json={"username": "alice", "password": "alice-password"})
    assert response.status_code == 503


def test_me_and_logout(client, directory):
    login = client.post("/api/auth/login", json={"username": "alice", "password": "alice-password"}).json()

    assert client.get("/api/auth/me").json()["user"]["username"] == "alice"
    assert client.post("/api/auth/logout").status_code == 403  # no CSRF header
    assert client.post("/api/auth/logout", headers={"X-CSRF-Token": login["csrfToken"]}).status_code == 204
    assert client.get("/api/auth/me").status_code == 401
