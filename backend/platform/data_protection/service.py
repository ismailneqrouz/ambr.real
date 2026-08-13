"""Data protection service (GDPR foundation).

Right-to-be-forgotten (erasure), subject-data export, data classification, and
retention policy — the compliance surface an enterprise buyer requires. Erasure
and export operate over the CRM contact/lead records and the subject's
intelligence; every action is audited. This is the orchestration + policy layer;
the actual field-level crypto-shredding binds to the storage adapters in
production.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from backend.core.context import RequestContext
from backend.security.permissions import Permission
from backend.services.audit_service import AuditService
from backend.services.configuration_service import ConfigScope, ConfigurationService
from backend.services.permission_service import PermissionService

# Data classification levels (Part 10).
CLASSIFICATIONS = ["public", "internal", "confidential", "restricted", "pii"]


class DataProtectionService:
    def __init__(
        self,
        *,
        permissions: PermissionService,
        audit: AuditService,
        config: ConfigurationService,
        domains=None,        # DomainSDK
        intelligence=None,   # IntelligenceSDK
    ) -> None:
        self._permissions = permissions
        self._audit = audit
        self._config = config
        self._domains = domains
        self._intelligence = intelligence

    # --- export (right to access / portability) ------------------------------

    def export_subject(self, ctx: RequestContext, *, subject_type: str, subject_id: str) -> dict[str, Any]:
        self._permissions.require(ctx, Permission.MANAGE_DATA_PROTECTION.value)
        bundle: dict[str, Any] = {"subject_type": subject_type, "subject_id": subject_id,
                                  "exported_at": datetime.now(timezone.utc).isoformat()}
        if self._domains is not None:
            svc = {"contact": "contacts", "lead": "leads", "company": "companies"}.get(subject_type)
            if svc:
                entity = getattr(self._domains, svc).find(ctx, subject_id)
                bundle["record"] = entity.__dict__ if entity else None
        if self._intelligence is not None:
            try:
                bundle["intelligence"] = self._intelligence.intelligence.get(ctx, subject_type, subject_id)
            except Exception:  # noqa: BLE001
                bundle["intelligence"] = None
        self._audit.record(ctx, action="data.exported", target_type=subject_type, target_id=subject_id)
        return bundle

    # --- erasure (right to be forgotten) -------------------------------------

    def erase_subject(self, ctx: RequestContext, *, subject_type: str, subject_id: str, reason: str = "") -> dict[str, Any]:
        """Erase a subject under the data-protection officer's authority.

        Erasure goes through the domain service's ``purge()`` path, which is
        authorized by ``MANAGE_DATA_PROTECTION`` itself — *not* the CRM
        delete/edit permission — so a DPO can erase without holding CRM
        operational rights. Failures are surfaced, never swallowed: the returned
        ``status`` is "completed" only when something was actually erased,
        "not_found" when the subject did not exist, and "failed" (with ``errors``)
        when erasure could not be performed. Hard crypto-shredding of historical
        copies binds to the storage adapter in production.
        """
        self._permissions.require(ctx, Permission.MANAGE_DATA_PROTECTION.value)
        erased: list[str] = []
        errors: list[str] = []
        svc = {"contact": "contacts", "lead": "leads", "company": "companies"}.get(subject_type)
        if self._domains is None or svc is None:
            errors.append(f"no erasure handler for subject_type '{subject_type}'")
        else:
            try:
                removed = getattr(self._domains, svc).purge(ctx, subject_id, reason=reason or "gdpr-erasure")
                if removed:
                    erased.append(f"crm.{subject_type}")
            except Exception as exc:  # noqa: BLE001 - report the failure, do not mask it
                errors.append(f"crm.{subject_type}: {type(exc).__name__}: {exc}")

        status = "completed" if erased else ("failed" if errors else "not_found")
        self._audit.record(
            ctx, action="data.erased", target_type=subject_type, target_id=subject_id,
            reason=reason, new_value={"status": status, "erased": erased, "errors": errors},
        )
        return {
            "subject_type": subject_type, "subject_id": subject_id,
            "erased": erased, "errors": errors, "status": status,
        }

    # --- retention + classification policy -----------------------------------

    def set_retention_days(self, ctx: RequestContext, *, data_type: str, days: int) -> None:
        self._permissions.require(ctx, Permission.MANAGE_DATA_PROTECTION.value)
        self._config.set(ctx, scope=ConfigScope.TENANT, key=f"retention.{data_type}_days", value=days)

    def retention_policy(self, ctx: RequestContext) -> dict[str, Any]:
        self._permissions.require(ctx, Permission.VIEW_PLATFORM.value)
        return {
            "classifications": CLASSIFICATIONS,
            "audit_retention_days": self._config.get(ctx, "retention.audit_days", 365),
            "execution_retention_days": self._config.get(ctx, "retention.execution_days", 90),
            "signal_retention_days": self._config.get(ctx, "retention.signal_days", 180),
        }
