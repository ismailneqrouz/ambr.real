"""AMBR internal SDK.

The single, stable surface through which every service, worker, and API handler
talks to the kernel. Instead of importing services directly, code depends on the
SDK namespaces:

    sdk.auth          sdk.permissions   sdk.config     sdk.events
    sdk.audit         sdk.context       sdk.memory     sdk.storage
    sdk.notifications sdk.execution     sdk.identity   sdk.sessions
    sdk.features

Benefits: services stay swappable behind the namespace, cross-cutting concerns
(context, audit) are consistent, and future services join by adding a namespace
rather than rewiring callers. This is "the internal language of AMBR".
"""

from backend.sdk.sdk import AmbrSDK, build_sdk

__all__ = ["AmbrSDK", "build_sdk"]
