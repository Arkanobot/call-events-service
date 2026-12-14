from enum import Enum

from pydantic import AwareDatetime, BaseModel, Field


class CallStatus(str, Enum):
    INITIATED = "initiated"
    RINGING = "ringing"
    IN_PROGRESS = "in-progress"
    COMPLETED = "completed"
    FAILED = "failed"


class WebhookEvent(BaseModel):
    event_id: str = Field(min_length=1)
    call_id: str = Field(min_length=1)
    status: CallStatus
    timestamp: AwareDatetime
    metadata: dict = Field(default_factory=dict)