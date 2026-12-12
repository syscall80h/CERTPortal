"""Encryption of tool credentials at rest (Fernet, key from CERTPORTAL_SECRET_KEY)."""

from cryptography.fernet import Fernet, InvalidToken

from app.config import get_settings


class SecretKeyMissing(RuntimeError):
    pass


def _fernet() -> Fernet:
    key = get_settings().secret_key
    if not key:
        raise SecretKeyMissing("CERTPORTAL_SECRET_KEY is not set; run `certportal generate-key`.")
    return Fernet(key.encode())


def encrypt(plaintext: str) -> bytes:
    return _fernet().encrypt(plaintext.encode())


def decrypt(token: bytes) -> str:
    try:
        return _fernet().decrypt(token).decode()
    except InvalidToken as error:
        raise SecretKeyMissing("Stored secret cannot be decrypted with the current key.") from error


def generate_key() -> str:
    return Fernet.generate_key().decode()
