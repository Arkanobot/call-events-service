from enum import Enum
from datetime import datetime

from pydantic import AwareDatetime, BaseModel, Field, ConfigDict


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

class CallState(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    call_id: str
    status: CallStatus
    status_timestamp: datetime
    updated_at: datetime