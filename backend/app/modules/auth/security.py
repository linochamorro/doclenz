"""Password hashing helpers using Argon2id."""

from pwdlib import PasswordHash

_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, encoded: str) -> bool:
    return _password_hash.verify(password, encoded)


def verify_and_update_password(password: str, encoded: str) -> tuple[bool, str | None]:
    return _password_hash.verify_and_update(password, encoded)
