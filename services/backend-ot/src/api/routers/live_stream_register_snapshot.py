"""Live stream register snapshot endpoint — returns the last 10 decoded register reads for a session."""

from fastapi import APIRouter, Depends, HTTPException, Query

from api.auth import CurrentPrincipal, authorize
from constants.auth import AUTH_PERMISSION_LIVE_STREAM
from helpers.live_stream_raw_registers.decode import build_registers
from helpers.live_stream_raw_registers.redis_history import LiveStreamHistoryStore
from helpers.live_stream_raw_registers.session_access import accessible_session_params
from schemas.api_models.live_stream_register_snapshot import (
    LiveStreamRegisterSnapshotEntry,
    LiveStreamRegisterSnapshotResponse,
)

router = APIRouter(
    prefix="/modbus-live-stream-register-snapshot",
    tags=["modbus-live-stream-register-snapshot"],
    dependencies=[
        Depends(authorize(AUTH_PERMISSION_LIVE_STREAM, read_permission=AUTH_PERMISSION_LIVE_STREAM))
    ],
)

_store = LiveStreamHistoryStore()


@router.get("/registers", response_model=LiveStreamRegisterSnapshotResponse)
async def get_live_stream_register_snapshot(
    principal: CurrentPrincipal,
    session_id: str = Query(..., description="session_id from the connected SSE event"),
):
    """
    Return the last 10 decoded register reads for a live stream session.

    Snapshots are ordered newest-first. timestamps[j] corresponds to registers[i].values[j].
    Returns empty lists if no polls have been recorded yet.
    Returns 404 if the session is unknown or its data has expired (TTL elapsed), 403 if it is
    a stream of a site the caller can't access.
    """
    params = await accessible_session_params(_store, session_id, principal)
    if params is None:
        raise HTTPException(status_code=404, detail="Session not found or expired")

    history = await _store.get_history(session_id)

    if not history:
        return LiveStreamRegisterSnapshotResponse(timestamps=[], registers=[])

    decoded_snapshots = [build_registers(snap["values"], params) for snap in history]
    timestamps = [snap["timestamp"] for snap in history]
    addresses = sorted(int(a) for a in decoded_snapshots[0])

    registers = [
        LiveStreamRegisterSnapshotEntry(
            address=addr,
            values=[register.value if (register := snap.get(str(addr))) else None
                    for snap in decoded_snapshots],
            label=decoded_snapshots[0][str(addr)].label,
            data_type=decoded_snapshots[0][str(addr)].data_type,
        )
        for addr in addresses
    ]

    return LiveStreamRegisterSnapshotResponse(timestamps=timestamps, registers=registers)
