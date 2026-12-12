import json
from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Role = Literal["admin", "lead", "analyst", "viewer"]


class Settings(BaseSettings):
    """All configuration comes from CERTPORTAL_* environment variables."""

    model_config = SettingsConfigDict(env_prefix="CERTPORTAL_", env_file=".env", extra="ignore")

    env: Literal["development", "production", "test"] = "production"
    database_url: str = "postgresql+psycopg://certportal:certportal@localhost:5432/certportal"
    # Fernet key used to encrypt tool credentials at rest. Generate with `certportal generate-key`.
    secret_key: str = ""
    timezone: str = "Europe/Paris"

    cookie_secure: bool = True
    session_idle_hours: int = 8
    session_max_hours: int = 12

    break_glass_lockout_attempts: int = 5
    break_glass_lockout_minutes: int = 15

    ldap_url: str = ""
    ldap_start_tls: bool = False
    ldap_ca_file: str | None = None
    ldap_bind_dn: str = ""
    ldap_bind_password: str = ""
    ldap_user_base: str = ""
    ldap_user_filter: str = "(&(objectClass=person)(sAMAccountName={username}))"
    ldap_attr_display_name: str = "displayName"
    ldap_attr_email: str = "mail"
    ldap_attr_groups: str = "memberOf"
    # JSON object mapping a role to a group DN, e.g. {"admin": "CN=DFIR-Admins,OU=Groups,DC=corp,DC=local"}
    ldap_role_groups: dict[Role, str] = Field(default_factory=dict)

    sync_interval_minutes: int = 5
    integration_timeout_seconds: float = 15.0

    @field_validator("ldap_role_groups", mode="before")
    @classmethod
    def _parse_role_groups(cls, value: object) -> object:
        if isinstance(value, str):
            return json.loads(value) if value.strip() else {}
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
