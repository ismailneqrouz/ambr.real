"""Reusable lifecycle engine (Part 13).

Lifecycle states are *declared as data*, never hardcoded across services. Each
domain defines a `StateMachine` (its states + allowed transitions, each optionally
gated by a permission and a guard predicate). The generic domain service uses it
to validate every state change, so "who can move a Lead to QUALIFIED and when" is
one declarative definition rather than scattered `if` statements.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional

from backend.core.context import RequestContext
from backend.core.errors import AuthorizationError, ValidationError

# A guard receives (entity, context) and returns True if the transition is allowed.
Guard = Callable[[object, RequestContext], bool]


@dataclass(frozen=True)
class Transition:
    source: str
    target: str
    required_permission: Optional[str] = None
    guard: Optional[Guard] = None
    description: str = ""


@dataclass
class StateMachine:
    name: str
    states: tuple[str, ...]
    initial: str
    transitions: tuple[Transition, ...] = field(default_factory=tuple)
    # Terminal states cannot transition further.
    terminal: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if self.initial not in self.states:
            raise ValueError(f"initial state '{self.initial}' not in states for {self.name}")
        for t in self.transitions:
            if t.source not in self.states or t.target not in self.states:
                raise ValueError(f"transition {t.source}->{t.target} uses unknown state in {self.name}")

    def is_valid_state(self, state: str) -> bool:
        return state in self.states

    def allowed_targets(self, source: str) -> list[str]:
        return [t.target for t in self.transitions if t.source == source]

    def _find(self, source: str, target: str) -> Optional[Transition]:
        for t in self.transitions:
            if t.source == source and t.target == target:
                return t
        return None

    def can_transition(self, source: str, target: str) -> bool:
        return self._find(source, target) is not None

    def validate_transition(
        self,
        *,
        entity: object,
        source: str,
        target: str,
        ctx: RequestContext,
        has_permission: Callable[[str], bool],
    ) -> Transition:
        """Raise if the transition is not allowed; return the Transition if it is.

        Checks, in order: target validity, terminality of source, an edge exists,
        the required permission is held, and the guard predicate passes.
        """
        if not self.is_valid_state(target):
            raise ValidationError(f"'{target}' is not a valid {self.name} state")
        if source in self.terminal:
            raise ValidationError(f"{self.name} is in terminal state '{source}' and cannot change")

        transition = self._find(source, target)
        if transition is None:
            raise ValidationError(
                f"illegal {self.name} transition '{source}' -> '{target}'",
                details={"allowed": self.allowed_targets(source)},
            )
        if transition.required_permission and not has_permission(transition.required_permission):
            raise AuthorizationError(
                f"missing permission to move {self.name} to '{target}'",
                details={"required_permission": transition.required_permission},
            )
        if transition.guard and not transition.guard(entity, ctx):
            raise ValidationError(
                f"guard condition failed for {self.name} transition to '{target}'"
            )
        return transition
