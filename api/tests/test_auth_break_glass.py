import pytest

from app.auth import break_glass
from app.models import AuditEvent

PASSWORD = "correct horse battery staple 42"


@pytest.fixture
def account(db):
    account = break_glass.set_password(db, PASSWORD)
    db.commit()
    return account


def test_short_password_is_rejected(db):
    with pytest.raises(ValueError):
        break_glass.set_password(db, "too-short")


def test_break_glass_login_is_admin_and_audited(client, account, db):
    response = client.post("/api/auth/break-glass", json={"password": PASSWORD})

    assert response.status_code == 200
    user = response.json()["user"]
    assert user["isBreakGlass"] is True
    assert user["role"] == "admin"
    assert db.query(AuditEvent).filter_by(event="auth.break_glass_login").count() == 1


def test_break_glass_cannot_use_the_ldap_form(client, account):
    response = client.post("/api/auth/login", json={"username": "break-glass", "password": PASSWORD})
    assert response.status_code == 401


def test_lockout_after_repeated_failures(client, account):
    for _ in range(5):
        assert client.post("/api/auth/break-glass", json={"password": "wrong"}).status_code == 401
    # Even the right password is refused while locked.
    assert client.post("/api/auth/break-glass", json={"password": PASSWORD}).status_code == 429


def test_rotating_the_password_closes_sessions(client, account, db):
    client.post("/api/auth/break-glass", json={"password": PASSWORD})
    assert client.get("/api/auth/me").status_code == 200

    break_glass.set_password(db, PASSWORD + " rotated")
    db.commit()

    assert client.get("/api/auth/me").status_code == 401


def test_without_account_login_fails(client):
    assert client.post("/api/auth/break-glass", json={"password": PASSWORD}).status_code == 401
