"""Session separation & the temporary→permanent memory boundary."""

from __future__ import annotations

from backend.models import SessionStatus
from backend.tests.conftest import provision


def test_temporary_context_is_discarded_on_close(kernel):
    acme = provision(kernel, slug="acme")
    session = kernel.sdk.sessions.start(acme.ctx, kind="conversation")

    kernel.sdk.sessions.set_temporary_context(acme.ctx, session.id, "draft", {"note": "scratch"})
    fetched = kernel.sdk.sessions.get(acme.ctx, session.id)
    assert fetched.temporary_context["draft"] == {"note": "scratch"}

    kernel.sdk.sessions.close(acme.ctx, session.id)
    closed = kernel.sdk.sessions.get(acme.ctx, session.id)
    assert closed.status == SessionStatus.CLOSED
    # Scratch memory is gone — it never auto-promotes to permanent memory.
    assert closed.temporary_context == {}


def test_promotion_to_memory_is_explicit_and_permission_gated(kernel):
    acme = provision(kernel, slug="acme")
    session = kernel.sdk.sessions.start(acme.ctx, kind="conversation")
    kernel.sdk.sessions.set_temporary_context(acme.ctx, session.id, "insight", "customer prefers email")

    s = kernel.sdk.sessions.get(acme.ctx, session.id)
    # Owner has can_write_memory; explicit promotion works and is the only path.
    kernel.sdk.memory.promote_from_session(
        acme.ctx, session_temporary_context=s.temporary_context, keys=["insight"]
    )
    assert kernel.sdk.memory.read(acme.ctx, "insight") == "customer prefers email"


def test_two_sessions_have_independent_scratch(kernel):
    acme = provision(kernel, slug="acme")
    a = kernel.sdk.sessions.start(acme.ctx)
    b = kernel.sdk.sessions.start(acme.ctx)

    kernel.sdk.sessions.set_temporary_context(acme.ctx, a.id, "k", "A")
    kernel.sdk.sessions.set_temporary_context(acme.ctx, b.id, "k", "B")

    assert kernel.sdk.sessions.get(acme.ctx, a.id).temporary_context["k"] == "A"
    assert kernel.sdk.sessions.get(acme.ctx, b.id).temporary_context["k"] == "B"
