import os

os.environ.setdefault("CERTPORTAL_DATABASE_URL", "postgresql+psycopg://certportal:certportal@localhost:5432/certportal_test")
os.environ["CERTPORTAL_ENV"] = "test"
os.environ["CERTPORTAL_COOKIE_SECURE"] = "false"
os.environ["CERTPORTAL_SECRET_KEY"] = "Zk6uVPhD0w1hJ2Wq3mE9yH5Y7kXbqQZ0aZb1cRk2Yt8="
os.environ["CERTPORTAL_LDAP_USER_BASE"] = "ou=people,dc=cert,dc=test"
os.environ["CERTPORTAL_LDAP_BIND_DN"] = "cn=svc-portal,ou=service,dc=cert,dc=test"
os.environ["CERTPORTAL_LDAP_BIND_PASSWORD"] = "service-password"
os.environ["CERTPORTAL_LDAP_ROLE_GROUPS"] = (
    '{"admin": "cn=dfir-admins,ou=groups,dc=cert,dc=test", "lead": "cn=dfir-leads,ou=groups,dc=cert,dc=test",'
    ' "analyst": "cn=dfir-analysts,ou=groups,dc=cert,dc=test", "viewer": "cn=dfir-readers,ou=groups,dc=cert,dc=test"}'
)

from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db import Base, get_engine, get_sessionmaker  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import User  # noqa: E402
from app.security.sessions import create_session  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def schema() -> None:
    # The fixture drops the whole schema: refuse anything but a dedicated test database.
    database = get_engine().url.database or ""
    if not database.endswith("_test"):
        pytest.exit(f"Refusing to run the tests on database {database!r}: its name must end with _test.", returncode=2)
    engine = get_engine()
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    config = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))
    config.attributes["configure_logger"] = False
    config.attributes["database_url"] = get_settings().database_url
    command.upgrade(config, "head")
    with engine.connect() as connection:
        SEEDED_TASK_TYPES.extend(connection.execute(text("SELECT key FROM task_types ORDER BY sort_order")).scalars())


# Task type keys the migrations seed, read before the first test empties the tables.
SEEDED_TASK_TYPES: list[str] = []


@pytest.fixture(autouse=True)
def clean_tables(schema) -> Iterator[None]:
    names = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with get_engine().begin() as connection:
        connection.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
    yield


@pytest.fixture
def db() -> Iterator[Session]:
    with get_sessionmaker()() as session:
        yield session


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
def client(app) -> TestClient:
    return TestClient(app)


def make_user(db: Session, username: str, role: str = "analyst", **fields) -> User:
    user = User(username=username, display_name=fields.pop("display_name", username.title()), role=role, auth_source="ldap", **fields)
    db.add(user)
    db.commit()
    return user


def sign_in(client: TestClient, db: Session, user: User) -> TestClient:
    """Attach a session cookie and CSRF header for `user` to the client."""
    token, session = create_session(db, user, None)
    db.commit()
    client.cookies.set("certportal_session", token, path="/api")
    client.headers["X-CSRF-Token"] = session.csrf_token
    return client


@pytest.fixture
def as_role(client: TestClient, db: Session):
    def factory(role: str, username: str | None = None) -> TestClient:
        user = make_user(db, username or f"{role}-user", role)
        sign_in(client, db, user)
        client.user = user  # type: ignore[attr-defined]
        return client

    return factory
