"""Temporal Connector (Part 5).

Integration boundary to Temporal.io — AMBR's durable workflow execution layer.
Builds on the Phase 1 `NullTemporalClient` and adds the fuller control surface the
AI Control Plane needs: start / cancel / pause / resume / signal / query / retry /
schedule / monitor, plus a per-tenant record of every workflow.

Simulated in the foundation phase: workflow state is tracked in-memory and moves
deterministically. The public surface matches what a real Temporal SDK client
would expose, so swapping the transport changes only this file.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

from backend.integrations.temporal.client import (
    NullTemporalClient,
    WorkflowStartRequest,
)


@dataclass
class WorkflowRecord:
    workflow_id: str
    run_id: str
    tenant_id: str
    workspace_id: str
    agent: str
    workflow_type: str
    status: str = "started"          # started | signalled | completed | failed | cancelled | paused
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    finished_at: Optional[datetime] = None
    retries: int = 0
    signals: list[str] = field(default_factory=list)


class TemporalConnector:
    def __init__(self, client: Optional[NullTemporalClient] = None) -> None:
        self._client = client or NullTemporalClient()
        self._lock = threading.RLock()
        self._records: dict[str, WorkflowRecord] = {}

    # --- lifecycle ------------------------------------------------------------

    def start_workflow(self, request: WorkflowStartRequest) -> WorkflowRecord:
        handle = self._client.start_workflow(request)
        record = WorkflowRecord(
            workflow_id=handle.workflow_id,
            run_id=handle.run_id,
            tenant_id=request.tenant_id,
            workspace_id=request.workspace_id,
            agent=request.metadata.get("agent", ""),
            workflow_type=request.workflow_type,
            status="started" if handle.status == "started" else "failed",
        )
        with self._lock:
            self._records[record.workflow_id] = record
        return record

    def signal_workflow(self, workflow_id: str, signal: str) -> WorkflowRecord:
        record = self._require(workflow_id)
        record.signals.append(signal)
        record.status = "signalled"
        return record

    def query_workflow(self, workflow_id: str) -> dict[str, Any]:
        record = self._require(workflow_id)
        return {
            "workflow_id": record.workflow_id,
            "status": record.status,
            "retries": record.retries,
            "signals": list(record.signals),
        }

    def pause_workflow(self, workflow_id: str) -> WorkflowRecord:
        record = self._require(workflow_id)
        record.status = "paused"
        return record

    def resume_workflow(self, workflow_id: str) -> WorkflowRecord:
        record = self._require(workflow_id)
        record.status = "started"
        return record

    def cancel_workflow(self, workflow_id: str) -> WorkflowRecord:
        record = self._require(workflow_id)
        record.status = "cancelled"
        record.finished_at = datetime.now(timezone.utc)
        return record

    def retry_workflow(self, workflow_id: str) -> WorkflowRecord:
        record = self._require(workflow_id)
        record.retries += 1
        record.status = "started"
        return record

    def complete_workflow(self, workflow_id: str, *, failed: bool = False) -> WorkflowRecord:
        record = self._require(workflow_id)
        record.status = "failed" if failed else "completed"
        record.finished_at = datetime.now(timezone.utc)
        return record

    # --- monitoring -----------------------------------------------------------

    def get_record(self, workflow_id: str) -> Optional[WorkflowRecord]:
        with self._lock:
            return self._records.get(workflow_id)

    def list_records(self, *, tenant_id: str) -> list[WorkflowRecord]:
        with self._lock:
            return [r for r in self._records.values() if r.tenant_id == tenant_id]

    def _require(self, workflow_id: str) -> WorkflowRecord:
        with self._lock:
            record = self._records.get(workflow_id)
        if not record:
            raise KeyError(f"unknown workflow {workflow_id}")
        return record
