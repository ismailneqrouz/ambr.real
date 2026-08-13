"""Domain SDK aggregate.

Groups the Phase 2 domain services under `sdk.domains`, keeping the internal
vocabulary consistent: `sdk.domains.leads.create_lead(ctx, ...)`,
`sdk.domains.deals.change_stage(ctx, ...)`, `sdk.domains.timeline.for_entity(...)`.

The domain services already expose clean, context-explicit methods, so the SDK
holds them directly rather than wrapping each in a thin namespace — the grouping
under `domains` is what provides the SDK ergonomics and swappability.
"""

from __future__ import annotations

from dataclasses import dataclass

from backend.domain.relationships import RelationshipEngine
from backend.services.analytics_service.service import AnalyticsService
from backend.services.campaign_service.service import CampaignService
from backend.services.client_service.service import ClientService
from backend.services.communication_service.service import CommunicationService
from backend.services.company_service.service import CompanyService
from backend.services.contact_service.service import ContactService
from backend.services.deal_service.service import DealService
from backend.services.knowledge_service.service import KnowledgeService
from backend.services.lead_service.service import LeadService
from backend.services.meeting_service.service import MeetingService
from backend.services.task_service.service import TaskService
from backend.services.timeline_service.service import TimelineService


@dataclass
class DomainSDK:
    companies: CompanyService
    clients: ClientService
    contacts: ContactService
    leads: LeadService
    deals: DealService
    campaigns: CampaignService
    communications: CommunicationService
    meetings: MeetingService
    tasks: TaskService
    knowledge: KnowledgeService
    timeline: TimelineService
    relationships: RelationshipEngine
    analytics: AnalyticsService
