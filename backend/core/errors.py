"""AMBR error taxonomy.

A single hierarchy of domain errors that the API gateway maps to HTTP responses
in exactly one place (`api/gateway/error_handling.py`). Services and repositories
raise these; they never raise raw HTTP exceptions, because a service must not
know it is being called over HTTP — it could equally be called by a worker.
"""

from __future__ import annotations

from typing import Any, Optional


class AmbrError(Exception):
    """Base class for all AMBR domain errors.

    `code` is a stable, machine-readable string the frontend can switch on.
    `http_status` is advisory metadata the gateway uses for mapping.
    """

    code: str = "ambr_error"
    http_status: int = 500

    def __init__(self, message: str, *, details: Optional[dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        return {"error": {"code": self.code, "message": self.message, "details": self.details}}


class ValidationError(AmbrError):
    code = "validation_error"
    http_status = 422


class AuthenticationError(AmbrError):
    code = "authentication_error"
    http_status = 401


class AuthorizationError(AmbrError):
    """Raised when an authenticated actor lacks a required permission."""

    code = "authorization_error"
    http_status = 403


class TenantIsolationError(AmbrError):
    """Raised when an operation would cross a tenant/workspace boundary.

    This is a hard security failure. It should be logged at high severity and,
    in production, alerted on — it means an isolation check caught what should
    have been structurally impossible.
    """

    code = "tenant_isolation_error"
    http_status = 403


class NotFoundError(AmbrError):
    code = "not_found"
    http_status = 404


class ConflictError(AmbrError):
    code = "conflict"
    http_status = 409


class RateLimitError(AmbrError):
    code = "rate_limited"
    http_status = 429


class FeatureDisabledError(AmbrError):
    """Raised when an action is gated behind a disabled feature flag."""

    code = "feature_disabled"
    http_status = 403


class ConfigurationError(AmbrError):
    code = "configuration_error"
    http_status = 500


class ExternalServiceError(AmbrError):
    """Raised when a downstream (CrewAI, Temporal, storage) call fails."""

    code = "external_service_error"
    http_status = 502
