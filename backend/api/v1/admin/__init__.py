"""Enterprise Admin Center + Platform API (Parts 6, 13, 15, 16, 22).

Under `/api/v1/admin`: health, metrics, traces, analytics, billing, secrets
(metadata only — plaintext never leaves the server), enterprise search, background
jobs, data protection, and the module/dependency map. All permission-gated
(`can_view_platform` to read, `can_manage_*` to act).
"""

from fastapi import APIRouter

from backend.api.v1.admin import billing, governance, observability, ops, secrets

admin_router = APIRouter(prefix="/admin")
for module in (observability, billing, secrets, ops, governance):
    admin_router.include_router(module.router)

__all__ = ["admin_router"]
