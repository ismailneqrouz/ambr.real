"""Campaign lifecycle state machine.

Starting/pausing/completing a campaign requires `can_launch_campaigns`, while
editing the draft requires `can_edit_campaigns` — the state machine encodes the
distinction so it is enforced uniformly.
"""

from __future__ import annotations

from backend.domain.state_machine import StateMachine, Transition
from backend.security.permissions import Permission
from backend.services.campaign_service.models import CampaignStatus as S

EDIT = Permission.EDIT_CAMPAIGNS.value
LAUNCH = Permission.LAUNCH_CAMPAIGNS.value

CAMPAIGN_STATE_MACHINE = StateMachine(
    name="campaign",
    states=(S.DRAFT, S.READY, S.RUNNING, S.PAUSED, S.COMPLETED),
    initial=S.DRAFT,
    terminal=(S.COMPLETED,),
    transitions=(
        Transition(S.DRAFT, S.READY, required_permission=EDIT),
        Transition(S.READY, S.RUNNING, required_permission=LAUNCH),
        Transition(S.RUNNING, S.PAUSED, required_permission=LAUNCH),
        Transition(S.PAUSED, S.RUNNING, required_permission=LAUNCH),
        Transition(S.RUNNING, S.COMPLETED, required_permission=LAUNCH),
        Transition(S.PAUSED, S.COMPLETED, required_permission=LAUNCH),
        Transition(S.READY, S.DRAFT, required_permission=EDIT),
    ),
)
