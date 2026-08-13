"""Contact service — controller for contacts.

On creation, a contact linked to a company is connected in the relationship
engine (Company → Contact), so the sales graph is built as data is entered.
"""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.domain.base_service import DomainConfig, DomainService
from backend.domain.relationships import RelationshipEngine
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.contact_service.events import ContactEvents
from backend.services.contact_service.lifecycle import CONTACT_STATE_MACHINE
from backend.services.contact_service.models import Contact
from backend.services.contact_service.repository import InMemoryContactRepository
from backend.services.contact_service.validators import validate_contact
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService
from backend.services.timeline_service.service import TimelineService

_CONFIG = DomainConfig(
    entity_type="contact",
    state_machine=CONTACT_STATE_MACHINE,
    perm_view=Permission.VIEW_CONTACTS.value,
    perm_edit=Permission.EDIT_CONTACTS.value,
    perm_delete=Permission.DELETE_CONTACTS.value,
    event_created=ContactEvents.CREATED,
    event_updated=ContactEvents.UPDATED,
    event_state_changed=ContactEvents.STATE_CHANGED,
    event_deleted=ContactEvents.DELETED,
)


class ContactService(DomainService[Contact]):
    def __init__(
        self,
        *,
        repository: InMemoryContactRepository,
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

    def create_contact(self, ctx: RequestContext, **fields: Any) -> Contact:
        contact = Contact(id=new_id("contact"), **fields)
        validate_contact(contact)
        created = self.create(ctx, contact)
        if created.company_id:
            self._relationships.relate(
                ctx, from_type="company", from_id=created.company_id,
                to_type="contact", to_id=created.id, kind="employs",
            )
        return created

    def list_for_company(self, ctx: RequestContext, company_id: str) -> list[Contact]:
        return self.list(ctx, predicate=lambda c: c.company_id == company_id)
