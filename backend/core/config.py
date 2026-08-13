"""Process-level settings (environment / bootstrap configuration).

This is distinct from the *ConfigurationService* (Part 6), which holds runtime,
tenant-overridable business configuration. `Settings` here is infrastructure
bootstrap only: which adapters to bind, secrets, ports. It is read once at
startup and is never tenant-specific.

Business rules never live here. If a value could reasonably differ per tenant or
per workspace, it belongs in the ConfigurationService, not in Settings.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Literal

Environment = Literal["local", "development", "staging", "production"]
AdapterMode = Literal["memory", "external"]


def _env(key: str, default: str) -> str:
    return os.environ.get(key, default)


def _env_bool(key: str, default: bool) -> bool:
    raw = os.environ.get(key)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(key: str, default: int) -> int:
    raw = os.environ.get(key)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    environment: Environment = field(default_factory=lambda: _env("AMBR_ENV", "local"))  # type: ignore[arg-type]
    service_name: str = field(default_factory=lambda: _env("AMBR_SERVICE_NAME", "ambr-backend"))
    api_version: str = field(default_factory=lambda: _env("AMBR_API_VERSION", "v1"))

    # Auth / security.
    jwt_secret: str = field(default_factory=lambda: _env("AMBR_JWT_SECRET", "dev-insecure-secret-change-me"))
    jwt_algorithm: str = field(default_factory=lambda: _env("AMBR_JWT_ALG", "HS256"))
    access_token_ttl_seconds: int = field(default_factory=lambda: _env_int("AMBR_ACCESS_TTL", 3600))
    session_idle_ttl_seconds: int = field(default_factory=lambda: _env_int("AMBR_SESSION_TTL", 1800))

    # Storage adapter selection. "memory" for this foundation phase; "external"
    # will bind the Postgres/Neo4j/Vector/Redis/ObjectStorage adapters once
    # real infrastructure is provisioned. Business logic is unaffected either way.
    storage_mode: AdapterMode = field(default_factory=lambda: _env("AMBR_STORAGE_MODE", "memory"))  # type: ignore[arg-type]
    event_bus_mode: AdapterMode = field(default_factory=lambda: _env("AMBR_EVENT_BUS_MODE", "memory"))  # type: ignore[arg-type]

    # Rate limiting / gateway.
    rate_limit_per_minute: int = field(default_factory=lambda: _env_int("AMBR_RATE_LIMIT", 600))
    enable_response_compression: bool = field(default_factory=lambda: _env_bool("AMBR_COMPRESSION", True))

    # External AI control plane (CrewAI + Temporal). URLs are placeholders in
    # this phase; the control plane is stubbed and does not call out.
    crewai_gateway_url: str = field(default_factory=lambda: _env("AMBR_CREWAI_URL", "http://localhost:9101"))
    temporal_host: str = field(default_factory=lambda: _env("AMBR_TEMPORAL_HOST", "localhost:7233"))

    log_level: str = field(default_factory=lambda: _env("AMBR_LOG_LEVEL", "INFO"))
    log_json: bool = field(default_factory=lambda: _env_bool("AMBR_LOG_JSON", False))

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached accessor so Settings is constructed exactly once per process."""
    return Settings()
