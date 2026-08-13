"""Session service.

Manages isolated, temporary interaction contexts. A session's `temporary_context`
is scratch memory that is explicitly NOT promoted to the Memory Foundation when
the session ends — promotion is a separate, audited operation performed by a
future memory service, never a side effect here. Sessions expire on idle TTL.
"""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.core.config import get_settings
from backend.core.errors import NotFoundError
from backend.core.ids import new_id
from backend.events.types import EventType
from backend.models import Session, SessionStatus
from backend.repositories.memory.platform import InMemorySessionRepository
from backend.services.event_service import EventService


class SessionService:
    def __init__(self, *, sessions: InMemorySessionRepository, events: EventService) -> None:
        self._sessions = sessions
        self._events = events

    def start(self, ctx: RequestContext, *, kind: str = "web") -> Session:
        actor = ctx.require_actor()
        session = self._sessions.create(
            Session(id=new_id("sess"), user_id=actor.id, kind=kind), ctx
        )
        self._events.publish(ctx, EventType.SESSION_STARTED.value, {"session_id": session.id})
        return session

    def get(self, ctx: RequestContext, session_id: str) -> Session:
        session = self._sessions.find_by_id(session_id, ctx)
        if not session:
            raise NotFoundError(f"session {session_id} not found")
        # Enforce idle expiry lazily on read.
        ttl = get_settings().session_idle_ttl_seconds
        if session.status in (SessionStatus.ACTIVE, SessionStatus.IDLE) and session.is_expired(ttl):
            session.status = SessionStatus.EXPIRED
            self._sessions.save(session, ctx)
        return session

    def touch(self, ctx: RequestContext, session_id: str) -> Session:
        session = self.get(ctx, session_id)
        session.record_activity()
        return self._sessions.save(session, ctx)

    def set_temporary_context(
        self, ctx: RequestContext, session_id: str, key: str, value: Any
    ) -> Session:
        """Write to scratch memory. Never persisted beyond the session."""
        session = self.get(ctx, session_id)
        session.temporary_context[key] = value
        session.record_activity()
        return self._sessions.save(session, ctx)

    def close(self, ctx: RequestContext, session_id: str) -> None:
        session = self.get(ctx, session_id)
        session.status = SessionStatus.CLOSED
        # Explicitly discard scratch memory. Promotion, if any, must have already
        # happened via an explicit memory operation before close.
        session.temporary_context = {}
        self._sessions.save(session, ctx)
        self._events.publish(ctx, EventType.SESSION_CLOSED.value, {"session_id": session_id})

    def list_active(self, ctx: RequestContext) -> list[Session]:
        return self._sessions.list(
            ctx, predicate=lambda s: s.status == SessionStatus.ACTIVE
        )
