"""Access tokens (compact JWT-style, HMAC-signed).

A dependency-free HS256 token implementation for the foundation phase. The claims
carry exactly what the middleware needs to rebuild a RequestContext without a DB
hit on every request: subject (user id), tenant, org. Permissions and workspace
are resolved fresh per request so a revoked grant takes effect immediately rather
than living in a long-lived token.

Swapping to a full `pyjwt`/JWKS setup later changes only this file.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Any, Optional

from backend.core.config import get_settings
from backend.core.errors import AuthenticationError


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def issue_token(
    *,
    subject: str,
    tenant_id: str,
    organization_id: Optional[str] = None,
    extra: Optional[dict[str, Any]] = None,
    ttl_seconds: Optional[int] = None,
) -> str:
    settings = get_settings()
    now = int(time.time())
    payload: dict[str, Any] = {
        "sub": subject,
        "tenant_id": tenant_id,
        "organization_id": organization_id,
        "iat": now,
        "exp": now + (ttl_seconds or settings.access_token_ttl_seconds),
    }
    if extra:
        payload.update(extra)

    header = {"alg": settings.jwt_algorithm, "typ": "JWT"}
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode())
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = f"{header_b64}.{payload_b64}".encode()
    signature = hmac.new(settings.jwt_secret.encode(), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(signature)}"


def decode_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
    except ValueError:
        raise AuthenticationError("malformed token")

    signing_input = f"{header_b64}.{payload_b64}".encode()
    expected = hmac.new(settings.jwt_secret.encode(), signing_input, hashlib.sha256).digest()
    if not hmac.compare_digest(_b64url_encode(expected), signature_b64):
        raise AuthenticationError("invalid token signature")

    payload = json.loads(_b64url_decode(payload_b64))
    if payload.get("exp", 0) < int(time.time()):
        raise AuthenticationError("token expired")
    return payload
