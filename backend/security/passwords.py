"""Password hashing.

Uses PBKDF2-HMAC-SHA256 from the standard library so the foundation has zero
third-party crypto dependencies. In production this module is the single place to
swap in argon2/bcrypt — nothing else in AMBR touches raw password material.
"""

from __future__ import annotations

import hashlib
import hmac
import os

_ITERATIONS = 240_000
_ALGO = "sha256"
_SALT_BYTES = 16


def hash_password(password: str) -> str:
    salt = os.urandom(_SALT_BYTES)
    dk = hashlib.pbkdf2_hmac(_ALGO, password.encode("utf-8"), salt, _ITERATIONS)
    return f"pbkdf2${_ALGO}${_ITERATIONS}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, algo, iters, salt_hex, hash_hex = stored.split("$")
    except ValueError:
        return False
    if scheme != "pbkdf2":
        return False
    dk = hashlib.pbkdf2_hmac(
        algo, password.encode("utf-8"), bytes.fromhex(salt_hex), int(iters)
    )
    return hmac.compare_digest(dk.hex(), hash_hex)
