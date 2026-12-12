import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from sqlalchemy import select

from app.models import AuditEvent, Case, Client, ExternalTicket, IncidentType, IntegrationConnection
from app.routers.integrations import get_runtime
from app.services.crypto import decrypt, encrypt
from app.services.integrations.sync import Runtime, run_cycle

from tests.conftest import make_user

RT = "https://rt.cert.test"
IRIS = "https://iris.cert.test"
RT_TOKEN = "rt-secret-token"
IRIS_KEY = "iris-secret-key"
VELO_CONFIG = """
api_connection_string: velociraptor.cert.test:8001
ca_certificate: "-----BEGIN CERTIFICATE-----"
client_cert: "-----BEGIN CERTIFICATE-----"
client_private_key: "-----BEGIN RSA PRIVATE KEY----- velo-private-key"
name: certportal
"""

RT_TICKETS = {
    "total": 2, "count": 2, "page": 1, "pages": 1, "per_page": 100,
    "items": [
        {
            "type": "ticket", "id": 101, "Subject": "Ransomware on file server", "Status": "open",
            "Owner": {"type": "user", "id": "alice"}, "Created": "2026-12-10T08:15:00Z",
            "CustomFields": [{"id": 7, "name": "Classification", "values": ["Malware"]}],
        },
        {
            "type": "ticket", "id": 102, "Subject": "Phishing wave", "Status": "new",
            "Owner": {"type": "user", "id": "Nobody"}, "Created": "2026-12-11T09:00:00Z", "CustomFields": [],
        },
    ],
}


def rt_handler(request: httpx.Request) -> httpx.Response:
    if request.headers.get("Authorization") != f"token {RT_TOKEN}":
        return httpx.Response(401, json={"message": "Unauthorized"})
    path = request.url.path
    if path == "/REST/2.0/rt":
        return httpx.Response(200, json={"Version": "5.0.7", "Plugins": ["RT::IR"]})
    if path == "/REST/2.0/tickets":
        assert request.url.params["query"] == "Queue = 'Incidents'"
        return httpx.Response(200, json=RT_TICKETS)
    if path == "/REST/2.0/customfields":
        assert json.loads(request.url.params["query"]) == [{"field": "Name", "value": "Classification"}]
        return httpx.Response(200, json={"pages": 1, "items": [{"type": "customfield", "id": 7}]})
    if path == "/REST/2.0/customfield/7/values":
        return httpx.Response(200, json={"pages": 1, "items": [{"name": "Malware"}, {"name": "Phishing"}]})
    return httpx.Response(404)


def iris_handler(request: httpx.Request) -> httpx.Response:
    if request.headers.get("Authorization") != f"Bearer {IRIS_KEY}":
        return httpx.Response(401, json={"status": "error", "message": "Permission denied"})
    if request.url.path == "/api/versions":
        return httpx.Response(200, json={"status": "success", "message": "", "data": {"iris_current": "v2.4.29", "api_current": "2.0.4"}})
    if request.url.path == "/manage/cases/list":
        case = {
            "case_id": 12, "case_name": "#12 - Contoso intrusion", "client_name": "Contoso", "owner": "Alice",
            "case_open_date": "12/09/2026", "case_close_date": "", "state_name": "Open", "classification": "intrusion",
        }
        return httpx.Response(200, json={"status": "success", "message": "", "data": [case]})
    return httpx.Response(404)


def tools(request: httpx.Request) -> httpx.Response:
    return rt_handler(request) if request.url.host == "rt.cert.test" else iris_handler(request)


class FakeVelociraptor:
    def __init__(self, fail: bool = False):
        self.fail = fail
        self.now = datetime.now(timezone.utc)

    def __call__(self, config, query, timeout):
        from app.services.integrations import ConnectorError

        assert config["api_connection_string"] == "velociraptor.cert.test:8001"
        if self.fail:
            raise ConnectorError("gRPC call failed: UNAVAILABLE.")
        if "scope()" in query:
            return [{"Version": "0.76.7"}]
        micros = lambda moment: int(moment.timestamp() * 1_000_000)  # noqa: E731
        return [
            {"last_seen_at": micros(self.now - timedelta(minutes=2))},
            {"last_seen_at": micros(self.now - timedelta(days=3))},
            {"last_seen_at": 0},
        ]


@pytest.fixture
def runtime(app):
    current = Runtime(transport=httpx.MockTransport(tools), velociraptor_runner=FakeVelociraptor())
    app.dependency_overrides[get_runtime] = lambda: current
    return current


def rtir_body(**overrides):
    return {"kind": "rtir", "name": "RTIR prod", "baseUrl": RT + "/", "secret": RT_TOKEN, **overrides}


def test_only_admins_manage_connections(as_role):
    client = as_role("lead")
    assert client.get("/api/integrations/connections").status_code == 403
    assert client.post("/api/integrations/connections", json=rtir_body()).status_code == 403


def test_secret_is_encrypted_and_never_returned(as_role, db):
    client = as_role("admin")
    response = client.post("/api/integrations/connections", json=rtir_body())
    assert response.status_code == 201
    body = response.json()
    assert body["hasSecret"] is True
    assert body["baseUrl"] == RT
    assert body["settings"]["queue"] == "Incidents"
    assert RT_TOKEN not in response.text
    stored = db.scalar(select(IntegrationConnection))
    assert RT_TOKEN.encode() not in stored.secret_encrypted
    assert decrypt(stored.secret_encrypted) == RT_TOKEN
    assert RT_TOKEN not in client.get("/api/integrations/connections").text
    event = db.scalar(select(AuditEvent).where(AuditEvent.event == "integration.created"))
    assert RT_TOKEN not in json.dumps(event.detail)


def test_update_keeps_the_secret_when_left_empty(as_role, db):
    client = as_role("admin")
    created = client.post("/api/integrations/connections", json=rtir_body()).json()
    body = {"name": "RTIR", "baseUrl": RT, "settings": {"queue": "Incidents 2"}, "secret": ""}
    assert client.put(f"/api/integrations/connections/{created['id']}", json=body).status_code == 200
    db.expire_all()
    stored = db.get(IntegrationConnection, created["id"])
    assert decrypt(stored.secret_encrypted) == RT_TOKEN
    assert stored.settings["queue"] == "Incidents 2"
    event = db.scalar(select(AuditEvent).where(AuditEvent.event == "integration.updated"))
    assert event.detail["fields"] == ["name", "settings"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"secret": None},
        {"baseUrl": "ftp://rt.cert.test"},
        {"settings": {"verifyTls": True, "caCert": "not a certificate"}},
        {"kind": "velociraptor", "secret": "not: [valid"},
        {"kind": "velociraptor", "secret": "api_connection_string: host:8001"},
    ],
)
def test_invalid_connections_are_refused(as_role, overrides):
    client = as_role("admin")
    assert client.post("/api/integrations/connections", json=rtir_body(**overrides)).status_code == 422


def test_duplicate_name_conflicts(as_role):
    client = as_role("admin")
    client.post("/api/integrations/connections", json=rtir_body())
    assert client.post("/api/integrations/connections", json=rtir_body()).status_code == 409


def test_rtir_test_and_sync(as_role, db, runtime):
    client = as_role("admin")
    connection = client.post("/api/integrations/connections", json=rtir_body()).json()
    tested = client.post(f"/api/integrations/connections/{connection['id']}/test").json()
    assert tested["lastTestOk"] is True
    assert tested["lastTestMessage"] == "RT 5.0.7 with RTIR"

    synced = client.post(f"/api/integrations/connections/{connection['id']}/sync").json()
    assert synced["lastSyncOk"] is True, synced["lastSyncMessage"]
    tickets = client.get("/api/integrations/tickets").json()
    by_id = {ticket["externalId"]: ticket for ticket in tickets}
    assert by_id["101"]["owner"] == "alice"
    assert by_id["101"]["classification"] == "Malware"
    assert by_id["101"]["url"] == f"{RT}/RTIR/Display.html?id=101"
    assert by_id["102"]["owner"] == ""
    assert [ticket["externalId"] for ticket in tickets] == ["102", "101"]
    assert client.get("/api/incident-types").json() == ["Malware", "Phishing"]


def test_resync_replaces_tickets_that_left_the_queue(as_role, db, runtime):
    client = as_role("admin")
    connection = client.post("/api/integrations/connections", json=rtir_body()).json()
    client.post(f"/api/integrations/connections/{connection['id']}/sync")
    RT_TICKETS["items"].append({"id": 103, "Subject": "Temporary", "Status": "new", "Owner": "Nobody", "Created": ""})
    try:
        client.post(f"/api/integrations/connections/{connection['id']}/sync")
        assert len(db.scalars(select(ExternalTicket)).all()) == 3
    finally:
        RT_TICKETS["items"].pop()
    client.post(f"/api/integrations/connections/{connection['id']}/sync")
    db.expire_all()
    assert sorted(ticket.external_id for ticket in db.scalars(select(ExternalTicket))) == ["101", "102"]


def test_rejected_credential_is_reported_without_leaking_it(as_role, runtime):
    client = as_role("admin")
    connection = client.post("/api/integrations/connections", json=rtir_body(secret="wrong-token")).json()
    tested = client.post(f"/api/integrations/connections/{connection['id']}/test").json()
    assert tested["lastTestOk"] is False
    assert tested["lastTestMessage"] == "HTTP 401: the credential was rejected."
    synced = client.post(f"/api/integrations/connections/{connection['id']}/sync").json()
    assert synced["lastSyncOk"] is False
    assert "wrong-token" not in json.dumps(synced)


def test_unreachable_tool_is_reported(as_role, app):
    def refuse(request):
        raise httpx.ConnectError("connection refused", request=request)

    app.dependency_overrides[get_runtime] = lambda: Runtime(transport=httpx.MockTransport(refuse))
    client = as_role("admin")
    connection = client.post("/api/integrations/connections", json=rtir_body()).json()
    tested = client.post(f"/api/integrations/connections/{connection['id']}/test").json()
    assert tested == tested | {"lastTestOk": False, "lastTestMessage": "Connection failed: the server cannot be reached."}


def test_iris_sync_and_case_link(as_role, db, runtime):
    client = as_role("admin")
    body = {"kind": "iris", "name": "IRIS", "baseUrl": IRIS, "secret": IRIS_KEY}
    connection = client.post("/api/integrations/connections", json=body).json()
    assert client.post(f"/api/integrations/connections/{connection['id']}/test").json()["lastTestMessage"] == "IRIS v2.4.29 (API 2.0.4)"
    assert client.post(f"/api/integrations/connections/{connection['id']}/sync").json()["lastSyncOk"] is True

    customer = Client(name="Contoso")
    db.add(customer)
    db.flush()
    db.add(Case(codename="BLUE HERON", client_id=customer.id, incident_type="Intrusion", iris_case_id="12"))
    db.commit()
    [ticket] = client.get("/api/integrations/tickets", params={"kind": "iris"}).json()
    assert ticket["client"] == "Contoso"
    assert ticket["openedAt"].startswith("2026-12-09")
    assert ticket["url"] == f"{IRIS}/case?cid=12"
    assert ticket["linkedCaseId"] == db.scalar(select(Case.id))
    assert client.get("/api/integrations/status").json()["ticketLinks"] == {"iris": f"{IRIS}/case?cid={{id}}"}


def test_velociraptor_status(as_role, db, runtime):
    client = as_role("admin")
    body = {"kind": "velociraptor", "name": "Velociraptor", "secret": VELO_CONFIG}
    connection = client.post("/api/integrations/connections", json=body).json()
    assert connection["baseUrl"] == "velociraptor.cert.test:8001"
    assert "velo-private-key" not in json.dumps(connection)
    assert client.post(f"/api/integrations/connections/{connection['id']}/test").json()["lastTestMessage"] == "Velociraptor 0.76.7"
    assert client.post(f"/api/integrations/connections/{connection['id']}/sync").json()["lastSyncMessage"] == "1 of 3 clients online"

    viewer = make_user(db, "reader", "viewer")
    from tests.conftest import sign_in

    sign_in(client, db, viewer)
    [collector] = client.get("/api/integrations/status").json()["collectors"]
    assert collector | {"lastSeenAt": None, "checkedAt": None} == {
        "id": connection["id"], "name": "Velociraptor", "reachable": True, "version": "0.76.7",
        "clientsOnline": 1, "clientsTotal": 3, "lastSeenAt": None, "checkedAt": None, "error": "",
    }

    runtime.velociraptor_runner = FakeVelociraptor(fail=True)
    sign_in(client, db, make_user(db, "root", "admin"))
    client.post(f"/api/integrations/connections/{connection['id']}/sync")
    [collector] = client.get("/api/integrations/status").json()["collectors"]
    assert collector["reachable"] is False
    assert collector["error"] == "gRPC call failed: UNAVAILABLE."
    assert collector["clientsTotal"] == 3


def test_worker_cycle_syncs_enabled_connections_and_purges_old_audit(db):
    db.add_all(
        [
            IntegrationConnection(kind="rtir", name="on", base_url=RT, settings={}, secret_encrypted=encrypt(RT_TOKEN)),
            IntegrationConnection(kind="rtir", name="off", base_url=RT, settings={}, secret_encrypted=encrypt(RT_TOKEN), enabled=False),
            AuditEvent(event="auth.login", actor_label="old", detail={}, at=datetime.now(timezone.utc) - timedelta(days=400)),
            AuditEvent(event="auth.login", actor_label="recent", detail={}),
        ]
    )
    db.commit()
    done, purged = run_cycle(db, Runtime(transport=httpx.MockTransport(tools)))
    assert (done, purged) == (1, 1)
    assert db.scalar(select(IntegrationConnection).where(IntegrationConnection.name == "off")).last_sync_at is None
    assert len(db.scalars(select(IncidentType)).all()) == 2
    assert [event.actor_label for event in db.scalars(select(AuditEvent))] == ["recent"]


def test_audit_log_filters(as_role, db):
    client = as_role("admin", "root")
    db.add_all(
        [
            AuditEvent(event="auth.login", actor_label="alice", detail={}, at=datetime(2026, 12, 1, 10, tzinfo=timezone.utc)),
            AuditEvent(event="auth.break_glass_login", actor_label="break-glass", detail={}, at=datetime(2026, 12, 5, 10, tzinfo=timezone.utc)),
            AuditEvent(event="integration.created", actor_label="root", detail={"name": "IRIS"}, at=datetime(2026, 12, 6, 10, tzinfo=timezone.utc)),
        ]
    )
    db.commit()
    labels = lambda **params: [item["actorLabel"] for item in client.get("/api/audit", params=params).json()]  # noqa: E731
    assert labels() == ["root", "break-glass", "alice"]
    assert labels(event="auth.") == ["break-glass", "alice"]
    assert labels(actor="BREAK") == ["break-glass"]
    assert labels(**{"from": "2026-12-02", "to": "2026-12-05"}) == ["break-glass"]
    assert "integration.created" in client.get("/api/audit/event-types").json()
    assert as_role("lead").get("/api/audit").status_code == 403
