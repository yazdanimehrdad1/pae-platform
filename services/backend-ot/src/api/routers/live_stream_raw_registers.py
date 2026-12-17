"""Modbus live stream raw registers endpoint — streams register reads over SSE.

A stream names its site, and only reads a Modbus endpoint registered on it (a device or its
aggregator). Its session belongs to that site: only callers with access to the site see it,
stop, resume or delete it.
"""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from api.auth import CurrentPrincipal, authorize, require_site_access
from constants.auth import AUTH_PERMISSION_LIVE_STREAM
from helpers.live_stream_raw_registers import live_stream_raw_registers_generator
from helpers.live_stream_raw_registers.redis_history import LiveStreamHistoryStore
from helpers.live_stream_raw_registers.session_access import (
    accessible_session_params,
    accessible_sessions,
)
from helpers.live_stream_raw_registers.targets import require_registered_endpoint
from schemas.api_models.live_stream_raw_registers import (
    LiveStreamDeleteAllSessionsResponse,
    LiveStreamDeleteSessionResponse,
    LiveStreamRawRegistersParams,
    LiveStreamSessionInfo,
    LiveStreamSessionsResponse,
    LiveStreamStopSessionResponse,
)
from services.server_sent_events import session_store

router = APIRouter(
    prefix="/modbus-live-stream-raw-registers", tags=["modbus-live-stream-raw-registers"],
    dependencies=[Depends(authorize(AUTH_PERMISSION_LIVE_STREAM))],
)

_history_store = LiveStreamHistoryStore()


@router.post("/stream", response_class=StreamingResponse)
async def start_live_stream_raw_registers(
    params: LiveStreamRawRegistersParams, request: Request, principal: CurrentPrincipal
):
    """
    Stream live Modbus raw register reads over Server-Sent Events.

    Connects to the target device, polls the specified register range at the given
    interval, and emits SSE events until duration expires or the client disconnects.
    `host`:`port` must be a device registered on `site_id` (or the aggregator its devices read
    through): 403 otherwise, and for a site the caller can't access; 404 for an unknown site.

    Events:
    - connected: first event, contains session_id for use with the stop/delete endpoints
    - poll: one reading per interval with all register values
    - error: Modbus or connection error (stream continues unless unrecoverable)
    - done: emitted once when the session ends
    """
    request.state.audit_site_id = params.site_id
    require_site_access(principal, params.site_id)
    await require_registered_endpoint(params.site_id, params.host, params.port)
    return StreamingResponse(
        live_stream_raw_registers_generator(params),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/sessions", response_model=LiveStreamSessionsResponse)
async def list_live_stream_sessions(
    principal: CurrentPrincipal,
    status: Literal["active", "stopped"] | None = Query(None, description="Filter by status. Omit to return all."),
):
    """
    List the sessions of the sites the caller can access, with their configs and status.

    - Omit `status` → all sessions with data in Redis (active + stopped within TTL)
    - `?status=active` → only currently polling sessions
    - `?status=stopped` → only sessions that have ended but whose data is still in Redis
    """
    active_ids = set(session_store.list_active())

    sessions = [
        LiveStreamSessionInfo(
            session_id=sid,
            status="active" if sid in active_ids else "stopped",
            site_id=p.site_id,
            host=p.host,
            port=p.port,
            server_address=p.server_address,
            kind=p.kind,
            start_address=p.start_address,
            end_address=p.end_address,
            interval=p.interval,
            duration=p.duration,
            modbus_address_mode=p.modbus_address_mode,
        )
        for sid, p in await accessible_sessions(_history_store, principal)
    ]

    if status:
        sessions = [s for s in sessions if s.status == status]

    return LiveStreamSessionsResponse(sessions=sessions)


@router.post("/stream/{session_id}/resume", response_class=StreamingResponse)
async def resume_live_stream_raw_registers(
    session_id: str, request: Request, principal: CurrentPrincipal
):
    """Resume a stopped session under the same session_id. History continues accumulating."""
    params = await accessible_session_params(_history_store, session_id, principal)
    if params is None:
        raise HTTPException(status_code=404, detail="Session not found or expired — start a new session")
    request.state.audit_site_id = params.site_id
    if session_id in set(session_store.list_active()):
        raise HTTPException(status_code=409, detail="Session is already active")
    await require_registered_endpoint(params.site_id, params.host, params.port)
    cancel_event = session_store.resume(session_id)
    return StreamingResponse(
        live_stream_raw_registers_generator(
            params,
            existing_session_id=session_id,
            existing_cancel_event=cancel_event,
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/stream/{session_id}/stop", status_code=200, response_model=LiveStreamStopSessionResponse)
async def stop_live_stream_raw_registers(session_id: str, request: Request, principal: CurrentPrincipal):
    """Stop polling. Redis data (session params + history) remains accessible until TTL expires."""
    params = await accessible_session_params(_history_store, session_id, principal)
    if params is None or not session_store.cancel(session_id):
        raise HTTPException(status_code=404, detail="Session not found or already stopped")
    request.state.audit_site_id = params.site_id
    return LiveStreamStopSessionResponse(stopped=session_id)


@router.delete("/stream/{session_id}", status_code=200, response_model=LiveStreamDeleteSessionResponse)
async def delete_live_stream_raw_registers(session_id: str, request: Request, principal: CurrentPrincipal):
    """Stop polling and delete all Redis data for this session immediately (a no-op for an
    unknown or expired session)."""
    params = await accessible_session_params(_history_store, session_id, principal)
    if params is not None:
        request.state.audit_site_id = params.site_id
        session_store.cancel(session_id)
        await _history_store.delete_session(session_id)
    return LiveStreamDeleteSessionResponse(deleted=session_id)


@router.delete("/sessions", status_code=200, response_model=LiveStreamDeleteAllSessionsResponse)
async def delete_all_live_stream_sessions(principal: CurrentPrincipal):
    """Cancel and delete every session the caller can see (all of them for a caller that sees
    every site)."""
    if principal.sees_all_sites:
        cancelled_count = session_store.cancel_all()
        deleted_ids = await _history_store.delete_all_sessions()
    else:
        deleted_ids = [sid for sid, _ in await accessible_sessions(_history_store, principal)]
        cancelled_count = sum(session_store.cancel(sid) for sid in deleted_ids)
        for sid in deleted_ids:
            await _history_store.delete_session(sid)
    return LiveStreamDeleteAllSessionsResponse(
        cancelled_active_sessions=cancelled_count,
        deleted_count=len(deleted_ids),
        deleted_sessions=deleted_ids,
    )
