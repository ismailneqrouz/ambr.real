"""Connectors to the external execution systems.

* `TemporalConnector` — start/signal/query/cancel external Temporal workflows.
* `CrewAIConnector`   — hand CrewAI one AIExecutionPackage and receive a result.

AMBR does not recreate Temporal or CrewAI. These are integration boundaries. In
the foundation phase they are simulated (no network), returning realistic handles
and structured results so the whole control-plane pipeline runs end to end.
"""

from backend.ai_control_plane.connectors.crewai_connector import CrewAIConnector, CrewAIResult
from backend.ai_control_plane.connectors.temporal_connector import (
    TemporalConnector,
    WorkflowRecord,
)

__all__ = ["TemporalConnector", "WorkflowRecord", "CrewAIConnector", "CrewAIResult"]
