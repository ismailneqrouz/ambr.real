"""Client service — controller for clients/accounts."""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.domain.base_service import DomainConfig, DomainService
from backend.domain.relationships import RelationshipEngine
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.client_service.events import ClientEvents
from backend.services.client_service.lifecycle import CLIENT_STATE_MACHINE
from backend.services.client_service.models import Client
from backend.services.client_service.repository import InMemoryClientRepository
from backend.services.client_service.validators import validate_client
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService
from backend.services.timeline_service.service import TimelineService

_CONFIG = DomainConfig(
    entity_type="client",
    state_machine=CLIENT_STATE_MACHINE,
    perm_view=Permission.VIEW_CLIENTS.value,
    perm_edit=Permission.EDIT_CLIENTS.value,
    perm_delete=Permission.DELETE_CLIENTS.value,
    event_created=ClientEvents.CREATED,
    event_updated=ClientEvents.UPDATED,
    event_state_changed=ClientEvents.STATUS_CHANGED,
    event_deleted=ClientEvents.DELETED,
)


class ClientService(DomainService[Client]):
    def __init__(
        self,
        *,
        repository: InMemoryClientRepository,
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

    def create_client(self, ctx: RequestContext, **fields: Any) -> Client:
        if fields.get("account_owner") is None:
            fields["account_owner"] = ctx.actor.id if ctx.actor else None
        client = Client(id=new_id("client"), **fields)
        validate_client(client)
        created = self.create(ctx, client)
        if created.company_id:
            self._relationships.relate(
                ctx, from_type="company", from_id=created.company_id,
                to_type="client", to_id=created.id, kind="is_client",
            )
        return created
