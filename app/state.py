from datetime import datetime

from app.schemas import CallStatus

STATUS_RANK = {
    CallStatus.INITIATED: 0,
    CallStatus.RINGING: 1,
    CallStatus.IN_PROGRESS: 2,
    CallStatus.COMPLETED: 3,
    CallStatus.FAILED: 3,
}


def should_replace(
    current_status: CallStatus,
    current_ts: datetime,
    new_status: CallStatus,
    new_ts: datetime,
) -> bool:
    """True if the incoming event should overwrite the stored call state."""
    current_rank = STATUS_RANK[current_status]
    new_rank = STATUS_RANK[new_status]
    if new_rank != current_rank:
        return new_rank > current_rank
    return new_ts > current_ts