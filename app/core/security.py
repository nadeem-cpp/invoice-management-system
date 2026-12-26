# Path: core/security.py
"""
Purpose:
    Provides password hashing utilities.

What it does:
    - Hashes and verifies passwords with Argon2id (argon2-cffi).
    - Exposes pwd_context with hash(), verify() and needs_rehash() for callers.
"""
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError


class PasswordContext:
    def __init__(self) -> None:
        self._hasher = PasswordHasher()

    def hash(self, password: str) -> str:
        return self._hasher.hash(password)

    def verify(self, password: str, hashed: str) -> bool:
        try:
            return self._hasher.verify(hashed, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError, TypeError):
            return False

    def needs_rehash(self, hashed: str) -> bool:
        return self._hasher.check_needs_rehash(hashed)


pwd_context = PasswordContext()
