"""LDAP / Active Directory authentication.

Flow: bind with the service account, search the user, then bind as the user with their password.
The user's password is never stored. A user without a recognised role group is refused.
"""

import ssl
from collections.abc import Callable
from dataclasses import dataclass

from ldap3 import ALL_ATTRIBUTES, Connection, Server, Tls
from ldap3.core.exceptions import LDAPException
from ldap3.utils.conv import escape_filter_chars

from app.config import Settings

ROLE_PRIORITY = ("admin", "lead", "analyst", "viewer")


@dataclass(frozen=True)
class DirectoryUser:
    username: str
    display_name: str
    email: str | None
    role: str


class DirectoryUnavailable(Exception):
    """The directory could not be reached or the service account was refused."""


class InvalidCredentials(Exception):
    pass


class NoRoleGroup(Exception):
    """Valid credentials but the user belongs to none of the configured groups."""


ConnectionFactory = Callable[[str, str], Connection]


def default_connection_factory(settings: Settings) -> ConnectionFactory:
    def connect(user: str, password: str) -> Connection:
        tls = None
        if settings.ldap_url.startswith("ldaps://") or settings.ldap_start_tls:
            tls = Tls(validate=ssl.CERT_REQUIRED, ca_certs_file=settings.ldap_ca_file)
        server = Server(settings.ldap_url, use_ssl=settings.ldap_url.startswith("ldaps://"), tls=tls, connect_timeout=10)
        connection = Connection(server, user=user, password=password, receive_timeout=10, raise_exceptions=False)
        connection.open()
        if settings.ldap_start_tls:
            connection.start_tls()
        return connection

    return connect


def _first(entry_attributes: dict, name: str) -> str | None:
    value = entry_attributes.get(name)
    if isinstance(value, list):
        return str(value[0]) if value else None
    return str(value) if value else None


def role_from_groups(groups: list[str], role_groups: dict[str, str]) -> str | None:
    normalised = {group.lower() for group in groups}
    for role in ROLE_PRIORITY:
        dn = role_groups.get(role)
        if dn and dn.lower() in normalised:
            return role
    return None


def authenticate(settings: Settings, username: str, password: str, factory: ConnectionFactory | None = None) -> DirectoryUser:
    # An empty password would be an anonymous bind, which many directories accept: refuse it.
    if not username or not password:
        raise InvalidCredentials()
    connect = factory or default_connection_factory(settings)

    try:
        service = connect(settings.ldap_bind_dn, settings.ldap_bind_password)
        if not service.bind():
            raise DirectoryUnavailable("Service account bind failed")
        search_filter = settings.ldap_user_filter.format(username=escape_filter_chars(username))
        service.search(settings.ldap_user_base, search_filter, attributes=ALL_ATTRIBUTES)
        entries = list(service.response or [])
        entries = [entry for entry in entries if entry.get("type", "searchResEntry") == "searchResEntry"]
        service.unbind()
    except LDAPException as error:
        raise DirectoryUnavailable(str(error)) from error

    if len(entries) != 1:
        raise InvalidCredentials()
    entry = entries[0]
    user_dn = entry["dn"]
    attributes = entry.get("attributes", {})

    try:
        user_connection = connect(user_dn, password)
        bound = user_connection.bind()
        user_connection.unbind()
    except LDAPException as error:
        raise DirectoryUnavailable(str(error)) from error
    if not bound:
        raise InvalidCredentials()

    groups = attributes.get(settings.ldap_attr_groups, []) or []
    if isinstance(groups, str):
        groups = [groups]
    role = role_from_groups([str(group) for group in groups], dict(settings.ldap_role_groups))
    if role is None:
        raise NoRoleGroup()

    return DirectoryUser(
        username=username.lower(),
        display_name=_first(attributes, settings.ldap_attr_display_name) or username,
        email=_first(attributes, settings.ldap_attr_email),
        role=role,
    )
