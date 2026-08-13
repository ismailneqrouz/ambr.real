"""Realtime WebSocket endpoint (Part 19).

The frontend opens one WebSocket per active workspace and receives control-plane
events (execution started/progress/completed, approval required, health changed)
the instant they happen — no polling. Auth is by access token + workspace id
passed as query params (WebSockets can't carry the normal Authorization header
through all clients); workspace membership is verified before any event flows.
"""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.core.errors import AmbrError
from backend.core.ids import new_request_id
from backend.core.logging import get_logger

router = APIRouter()
logger = get_logger("ambr.ai.ws")


@router.websocket("/realtime/ws")
async def realtime_ws(websocket: WebSocket) -> None:
    kernel = websocket.app.state.kernel
    token = websocket.query_params.get("token", "")
    workspace_id = websocket.query_params.get("workspace_id", "")

    # Authenticate + authorize before accepting the stream.
    try:
        ctx = kernel.sdk.auth.context_from_token(new_request_id(), token)
        user = kernel.sdk.identity.get_user(ctx, ctx.require_actor().id)
        if not workspace_id or workspace_id not in set(user.workspace_ids):
            await websocket.close(code=4403)
            return
    except AmbrError:
        await websocket.close(code=4401)
        return

    await websocket.accept()
    hub = kernel.control_plane.realtime
    conn = hub.register(tenant_id=ctx.require_tenant(), workspace_id=workspace_id)
    await websocket.send_json({"type": "ai.realtime.connected", "workspace_id": workspace_id})

    try:
        while True:
            # Wait for the next control-plane message (with a heartbeat timeout).
            try:
                message = await asyncio.wait_for(conn.queue.get(), timeout=30.0)
                await websocket.send_json(message)
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "ai.realtime.heartbeat"})
    except WebSocketDisconnect:
        pass
    except Exception:  # noqa: BLE001 - ensure we always deregister
        logger.exception("realtime websocket error")
    finally:
        hub.unregister(conn)
