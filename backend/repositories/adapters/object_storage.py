"""Object storage adapter surface (prepared).

Backs large binary artifacts: call recordings, generated video, data exports,
uploaded knowledge documents. Objects are keyed under a tenant/workspace prefix
(`{tenant_id}/{workspace_id}/...`) and access is brokered through short-lived
signed URLs issued only after a permission check — the frontend never gets a raw
bucket path.
"""

from __future__ import annotations

from typing import BinaryIO


class ObjectStorageConfig:
    def __init__(self, bucket: str, *, endpoint: str = "", region: str = "") -> None:
        self.bucket = bucket
        self.endpoint = endpoint
        self.region = region


class ObjectStorageAdapter:
    def __init__(self, config: ObjectStorageConfig) -> None:
        self.config = config

    async def put(self, key: str, data: BinaryIO) -> str:  # pragma: no cover - stub
        raise NotImplementedError(
            "ObjectStorageAdapter is prepared but not implemented in the foundation phase"
        )

    async def signed_url(self, key: str, *, ttl_seconds: int = 300) -> str:  # pragma: no cover
        raise NotImplementedError
