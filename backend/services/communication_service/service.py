"""Communication service — controller for the unified communication layer.

Provides `log_outbound`, `log_inbound`, and `complete_call` helpers that create
the record and emit the channel-appropriate event. Each communication is related
to its lead in the relationship graph so a lead's timeline can pull every touch.
"""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.domain.base_service import DomainConfig, DomainService
from backend.domain.relationships import RelationshipEngine
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.communication_service.events import CommunicationEvents
from backend.services.communication_service.lifecycle import COMMUNICATION_STATE_MACHINE
from backend.services.communication_service.models import (
    Communication,
    CommunicationDirection,
    CommunicationStatus,
    CommunicationType,
)
from backend.services.communication_service.repository import InMemoryCommunicationRepository
from backend.services.communication_service.validators import validate_communication
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService
from backend.services.timeline_service.service import TimelineService

_CONFIG = DomainConfig(
    entity_type="communication",
    state_machine=COMMUNICATION_STATE_MACHINE,
    perm_view=Permission.VIEW_COMMUNICATIONS.value,
    perm_edit=Permission.SEND_COMMUNICATIONS.value,
    perm_delete=Permission.SEND_COMMUNICATIONS.value,
    event_created=CommunicationEvents.CREATED,
    event_updated=CommunicationEvents.UPDATED,
    event_state_changed=CommunicationEvents.STATE_CHANGED,
    event_deleted=CommunicationEvents.DELETED,
)


class CommunicationService(DomainService[Communication]):
    def __init__(
        self,
        *,
        repository: InMemoryCommunicationRepository,
        permissions: PermissionService,
        events: EventService,
        audit: AuditService,
        timeline: TimelineService,
        relationships: RelationshipEngine,
    ) -> None:
        super().__init__(
            config=_CONFIG, repository=repository, permissions=permissions,
            events=events, audit=audit, timeline=timeline,
        )
        self._relationships = relationships

    def _create(self, ctx: RequestContext, **fields: Any) -> Communication:
        comm = Communication(id=new_id("comm"), **fields)
        validate_communication(comm)
        created = self.create(ctx, comm)
        if created.lead_id:
            self._relationships.relate(
                ctx, from_type="lead", from_id=created.lead_id,
                to_type="communication", to_id=created.id, kind="touch",
            )
        return created

    def log_outbound(self, ctx: RequestContext, **fields: Any) -> Communication:
        fields["direction"] = CommunicationDirection.OUTBOUND
        comm = self._create(ctx, **fields)
        sent = self.change_state(ctx, comm.id, CommunicationStatus.SENT, reason="sent")
        self._events.publish(ctx, CommunicationEvents.MESSAGE_SENT, {"id": comm.id, "type": comm.type})
        return sent

    def log_inbound(self, ctx: RequestContext, **fields: Any) -> Communication:
        fields["direction"] = CommunicationDirection.INBOUND
        comm = self._create(ctx, **fields)
        received = self.change_state(ctx, comm.id, CommunicationStatus.RECEIVED, reason="received")
        self._events.publish(ctx, CommunicationEvents.MESSAGE_RECEIVED, {"id": comm.id, "type": comm.type})
        return received

    def complete_call(self, ctx: RequestContext, *, duration_seconds: int, **fields: Any) -> Communication:
        fields["type"] = CommunicationType.CALL
        fields["direction"] = fields.get("direction", CommunicationDirection.OUTBOUND)
        fields["duration_seconds"] = duration_seconds
        comm = self._create(ctx, **fields)
        self._events.publish(
            ctx, CommunicationEvents.CALL_COMPLETED,
            {"id": comm.id, "duration_seconds": duration_seconds},
        )
        return comm

    def list_for_lead(self, ctx: RequestContext, lead_id: str) -> list[Communication]:
        return self.list(ctx, predicate=lambda c: c.lead_id == lead_id)
