"""Company service — business logic controller for companies.

Composes the generic `DomainService` with company-specific config, validators,
and the enrichment operation. Everything else (CRUD, lifecycle, events, timeline,
audit) is inherited.
"""

from __future__ import annotations

from typing import Any

from backend.core.context import RequestContext
from backend.core.ids import new_id
from backend.domain.base_service import DomainConfig, DomainService
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.company_service.events import CompanyEvents
from backend.services.company_service.lifecycle import COMPANY_STATE_MACHINE
from backend.services.company_service.models import Company, CompanyStatus
from backend.services.company_service.repository import InMemoryCompanyRepository
from backend.services.company_service.validators import validate_company
from backend.services.event_service import EventService
from backend.services.permission_service import PermissionService
from backend.services.timeline_service.service import TimelineService

_CONFIG = DomainConfig(
    entity_type="company",
    state_machine=COMPANY_STATE_MACHINE,
    perm_view=Permission.VIEW_COMPANIES.value,
    perm_edit=Permission.EDIT_COMPANIES.value,
    perm_delete=Permission.DELETE_COMPANIES.value,
    event_created=CompanyEvents.CREATED,
    event_updated=CompanyEvents.UPDATED,
    event_state_changed=CompanyEvents.STATE_CHANGED,
    event_deleted=CompanyEvents.DELETED,
)


class CompanyService(DomainService[Company]):
    def __init__(
        self,
        *,
        repository: InMemoryCompanyRepository,
        permissions: PermissionService,
        events: EventService,
        audit: AuditService,
        timeline: TimelineService,
    ) -> None:
        super().__init__(
            config=_CONFIG, repository=repository, permissions=permissions,
            events=events, audit=audit, timeline=timeline,
        )

    def create_company(self, ctx: RequestContext, **fields: Any) -> Company:
        company = Company(id=new_id("company"), **fields)
        validate_company(company)
        return self.create(ctx, company)

    def enrich(self, ctx: RequestContext, company_id: str, enrichment: dict[str, Any]) -> Company:
        """Apply enrichment data (from an import or a future external agent).

        Enrichment marks provenance on the metadata and moves NEW → ENRICHED. It
        never fabricates data here — it stores what a caller provides.
        """
        def _apply(company: Company) -> None:
            for key in ("industry", "size", "revenue_range", "employees",
                        "market_segment", "business_model", "growth_stage"):
                if key in enrichment and enrichment[key] is not None:
                    setattr(company, key, enrichment[key])
            if "technology_stack" in enrichment:
                company.technology_stack = list(enrichment["technology_stack"])
            if "company_profile" in enrichment:
                company.company_profile.update(enrichment["company_profile"])
            company.metadata.source = enrichment.get("source", "enrichment")
            company.metadata.created_by_ai = bool(enrichment.get("by_ai", False))

        updated = self.update(ctx, company_id, _apply)
        self._events.publish(ctx, CompanyEvents.ENRICHED, {"id": company_id})
        self._timeline.record(
            ctx, entity_type="company", entity_id=company_id, event_type="enriched",
        )
        if updated.status == CompanyStatus.NEW:
            updated = self.change_state(ctx, company_id, CompanyStatus.ENRICHED, reason="enrichment")
        return updated
