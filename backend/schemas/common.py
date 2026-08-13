"""Shared response envelopes.

Every response carries the correlation metadata assembled by the gateway
(request_id, timestamp) so clients can trace and support can debug. Errors use a
single stable shape mirroring `AmbrError.to_dict()`.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ResponseMeta(BaseModel):
    request_id: str
    timestamp: datetime
    api_version: str


class Envelope(BaseModel, Generic[T]):
    data: T
    meta: ResponseMeta


class ErrorBody(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    error: ErrorBody
    meta: Optional[ResponseMeta] = None
