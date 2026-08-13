"""AMBR Execution Operating System (Phase 5).

The Business Execution OS. Where Phase 4 governs *AI* executions, Phase 5 governs
**every** business action as a first-class execution: import leads, enrich,
launch a campaign, generate a proposal, request approval, update the CRM, send a
notification, refresh analytics. Everything becomes an execution.

AMBR does not reason (CrewAI) and does not run durable workflows (Temporal). This
layer decides WHEN / WHAT / WHY to execute, coordinates dependencies, queues and
prioritizes work, pauses for human approval, notifies, recovers, and records
every execution forever — then dispatches the actual work to the right place
(the Phase 4 AI control plane, the Phase 2 domain services, ...) via typed
handlers.

Composition (`execution_os.py`):

    ExecutionOS
      ├─ ExecutionManager    lifecycle authority (create→…→archive)
      ├─ HandlerRegistry     one handler per execution_type ("everything is an execution")
      ├─ QueueService        named queues with live counts (Part 9)
      ├─ PriorityEngine      score every execution (Part 8)
      ├─ DependencyEngine    sequential/parallel/conditional deps (Part 7)
      ├─ Scheduler           time/cron/delay scheduling (Part 5, 21)
      ├─ ResourceScheduler   capacity throttling (Part 10)
      ├─ AutomationEngine    triggers → rules → actions (Parts 3–6, 20)
      ├─ ApprovalCenter      single/multi-step/escalation (Part 11)
      ├─ HumanTaskService    workflows that pause for people (Part 12)
      ├─ NotificationCenter  unified multi-channel notifications (Part 13)
      ├─ ExecutionHistory    append-only, never overwritten (Part 14)
      ├─ SnapshotStore       replayable snapshots (Part 15)
      ├─ RecoveryEngine      resumable execution after a crash (Part 16)
      ├─ ExecutionSearch     query by many dimensions (Part 17)
      ├─ ExecutionMetrics    queue/exec/approval/cost metrics (Part 18)
      └─ RetryManager        backoff + retry policy
"""

from backend.execution_os.execution_os import ExecutionOS, build_execution_os

__all__ = ["ExecutionOS", "build_execution_os"]
