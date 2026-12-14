from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import Base, engine, get_db
from app.models import Call, Event
from app.schemas import CallStatus, WebhookEvent, WebhookEvent, CallState
from app.state import should_replace

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Call Events Service", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/webhooks")
def receive_webhook(payload: WebhookEvent, db: Session = Depends(get_db)):
    # 1. record the event; the PK makes duplicates a no-op
    event_stmt = (
        insert(Event.__table__)
        .values(
            event_id=payload.event_id,
            call_id=payload.call_id,
            status=payload.status.value,
            timestamp=payload.timestamp,
            metadata=payload.metadata,
        )
        .on_conflict_do_nothing(index_elements=["event_id"])
        .returning(Event.__table__.c.event_id)
    )
    inserted = db.execute(event_stmt).scalar_one_or_none()
    if inserted is None:
        return {"event_id": payload.event_id, "duplicate": True, "applied": False}

    # 2. first event for this call? create the row
    call_stmt = (
        insert(Call.__table__)
        .values(
            call_id=payload.call_id,
            status=payload.status.value,
            status_timestamp=payload.timestamp,
        )
        .on_conflict_do_nothing(index_elements=["call_id"])
        .returning(Call.__table__.c.call_id)
    )
    applied = db.execute(call_stmt).scalar_one_or_none() is not None

    # 3. otherwise lock the row and apply the ordering rule
    if not applied:
        call = db.get(Call, payload.call_id, with_for_update=True)
        if should_replace(
            CallStatus(call.status),
            call.status_timestamp,
            payload.status,
            payload.timestamp,
        ):
            call.status = payload.status.value
            call.status_timestamp = payload.timestamp
            applied = True

    db.commit()
    return {"event_id": payload.event_id, "duplicate": False, "applied": applied}


@app.get("/calls/{call_id}", response_model=CallState)
def get_call(call_id: str, db: Session = Depends(get_db)):
    call = db.get(Call, call_id)
    if call is None:
        raise HTTPException(status_code=404, detail="Call not found")
    return call