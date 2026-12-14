from sqlalchemy import text
from itertools import permutations

import pytest

def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
    

def make_event(event_id, call_id, status, timestamp):
    return {
        "event_id": event_id,
        "call_id": call_id,
        "status": status,
        "timestamp": timestamp,
        "metadata": {},
    }


def count_events(event_id):
    
    from app.db import engine
    
    with engine.connect() as conn:
        return conn.execute(
            text("select count(*) from events where event_id = :id"),
            {"id": event_id},
        ).scalar_one()


def test_duplicate_event_is_stored_once(client):
    payload = make_event("evt_dup1", "call_dup", "completed", "2024-01-15T10:30:00Z")

    first = client.post("/webhooks", json=payload)
    second = client.post("/webhooks", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200  # 200, not an error, so providers stop retrying
    assert first.json()["duplicate"] is False
    assert second.json()["duplicate"] is True
    assert count_events("evt_dup1") == 1

    state = client.get("/calls/call_dup").json()
    assert state["status"] == "completed"
 
 
def test_out_of_order_event_does_not_regress_state(client):
    completed = make_event("evt_ooo1", "call_ooo", "completed", "2024-01-15T10:05:00Z")
    in_progress = make_event("evt_ooo2", "call_ooo", "in-progress", "2024-01-15T10:00:00Z")

    first = client.post("/webhooks", json=completed)
    second = client.post("/webhooks", json=in_progress)

    assert first.json()["applied"] is True
    assert second.status_code == 200
    assert second.json()["duplicate"] is False  # a new event, not a redelivery
    assert second.json()["applied"] is False  # but it must not change state

    state = client.get("/calls/call_ooo").json()
    assert state["status"] == "completed"

    # the late event is still kept in the raw log
    assert count_events("evt_ooo1") == 1
    assert count_events("evt_ooo2") == 1

LIFECYCLE = [
    ("initiated", "2024-01-15T10:00:00Z"),
    ("ringing", "2024-01-15T10:00:05Z"),
    ("in-progress", "2024-01-15T10:00:20Z"),
    ("completed", "2024-01-15T10:05:00Z"),
]


@pytest.mark.parametrize(
    "order",
    list(permutations(range(len(LIFECYCLE)))),
    ids=lambda o: "-".join(map(str, o)),
)
def test_any_delivery_order_ends_completed(client, order):
    for i in order:
        status, ts = LIFECYCLE[i]
        resp = client.post(
            "/webhooks",
            json=make_event(f"evt_perm_{i}", "call_perm", status, ts),
        )
        assert resp.status_code == 200

    assert client.get("/calls/call_perm").json()["status"] == "completed"