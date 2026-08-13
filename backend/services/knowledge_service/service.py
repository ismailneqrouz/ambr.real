"""Knowledge service — controller for knowledge documents."""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.domain.base_service import DomainConfig, DomainService
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.event_service import EventService
from backend.services.knowledge_service.events import KnowledgeEvents
from backend.services.knowledge_service.lifecycle import KNOWLEDGE_STATE_MACHINE
from backend.services.knowledge_service.models import KnowledgeDocument
from backend.services.knowledge_service.repository import InMemoryKnowledgeRepository
from backend.services.knowledge_service.validators import validate_knowledge
from backend.services.permission_service import PermissionService
from backend.services.timeline_service.service import TimelineService

_CONFIG = DomainConfig(
    entity_type="knowledge",
    state_machine=KNOWLEDGE_STATE_MACHINE,
    perm_view=Permission.VIEW_KNOWLEDGE.value,
    perm_edit=Permission.EDIT_KNOWLEDGE.value,
    perm_delete=Permission.EDIT_KNOWLEDGE.value,
    event_created=KnowledgeEvents.CREATED,
    event_updated=KnowledgeEvents.UPDATED,
    event_state_changed=KnowledgeEvents.STATE_CHANGED,
    event_deleted=KnowledgeEvents.DELETED,
)


class KnowledgeService(DomainService[KnowledgeDocument]):
    def __init__(
        self,
        *,
        repository: InMemoryKnowledgeRepository,
        permissions: PermissionService,
        events: EventService,
        audit: AuditService,
        timeline: TimelineService,
    ) -> None:
        super().__init__(
            config=_CONFIG, repository=repository, permissions=permissions,
            events=events, audit=audit, timeline=timeline,
        )

    def create_document(self, ctx: RequestContext, **fields: Any) -> KnowledgeDocument:
        doc = KnowledgeDocument(id=new_id("kb"), **fields)
        validate_knowledge(doc)
        return self.create(ctx, doc)
