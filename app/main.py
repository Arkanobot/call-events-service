from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import Base, engine, get_db
from app.models import Event
from app.schemas import WebhookEvent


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
    stmt = (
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
    inserted = db.execute(stmt).scalar_one_or_none()
    db.commit()
    return {"event_id": payload.event_id, "duplicate": inserted is None}