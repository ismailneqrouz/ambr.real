"""TOTP (RFC 6238) — time-based one-time passwords for 2-step verification.

Pure-stdlib implementation (HMAC-SHA1, 30s step, 6 digits) so AMBR needs no
external dependency and no email provider. A user enables 2FA by scanning the
`otpauth://` URI with an authenticator app; login then requires a fresh code.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import struct
import time
from urllib.parse import quote

_STEP = 30
_DIGITS = 6


def generate_secret() -> str:
    """A new base32 TOTP secret (no padding), suitable for authenticator apps."""
    return base64.b32encode(os.urandom(20)).decode("ascii").rstrip("=")


def _hotp(secret_b32: str, counter: int) -> str:
    key = base64.b32decode(secret_b32 + "=" * (-len(secret_b32) % 8))
    mac = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = mac[-1] & 0x0F
    code = (struct.unpack(">I", mac[offset : offset + 4])[0] & 0x7FFFFFFF) % (10 ** _DIGITS)
    return str(code).zfill(_DIGITS)


def verify_totp(secret_b32: str, code: str, *, window: int = 1) -> bool:
    """True if `code` matches the secret within ±`window` time steps (clock skew)."""
    if not secret_b32 or not code:
        return False
    code = code.strip().replace(" ", "")
    if not code.isdigit():
        return False
    code = code.zfill(_DIGITS)
    counter = int(time.time()) // _STEP
    for w in range(-window, window + 1):
        if hmac.compare_digest(_hotp(secret_b32, counter + w), code):
            return True
    return False


def otpauth_uri(secret_b32: str, *, account: str, issuer: str = "AMBR") -> str:
    """The otpauth:// URI an authenticator app scans (rendered as a QR client-side)."""
    label = quote(f"{issuer}:{account}")
    return f"otpauth://totp/{label}?secret={secret_b32}&issuer={quote(issuer)}&digits={_DIGITS}&period={_STEP}"
