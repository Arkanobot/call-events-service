# Call Events Service

Receives call status webhooks from telephony providers and exposes the current state of any call. Events can arrive duplicated and out of order; the service handles both.

**Stack:** Python 3.12, FastAPI, PostgreSQL 16, SQLAlchemy 2, Docker Compose.

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) with Compose v2, installed **and running** (on Windows/macOS, start Docker Desktop first)
- Python 3.12+, only needed if you want to run the tests locally

## Run it

```bash
docker compose up --build
```

- API: http://localhost:8000
- Interactive docs (Swagger): http://localhost:8000/docs

Tables are created automatically on startup.

## API

### `POST /webhooks`

```json
{
  "event_id": "evt_abc123",
  "call_id": "call_xyz",
  "status": "completed",
  "timestamp": "2024-01-15T10:30:00Z",
  "metadata": {}
}
```

Valid statuses: `initiated`, `ringing`, `in-progress`, `completed`, `failed`. The timestamp must include a timezone.

Response:

```json
{"event_id": "evt_abc123", "duplicate": false, "applied": true}
```

- `duplicate`: this `event_id` was already received
- `applied`: this event changed the stored call state

Both redeliveries and stale events return `200`, so providers don't keep retrying.

### `GET /calls/{call_id}`

Returns the current state of the call, or `404` if the call is unknown.

```json
{
  "call_id": "call_xyz",
  "status": "completed",
  "status_timestamp": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:01.123456Z"
}
```

### `GET /health`

Liveness check.

## Run the tests

The API tests need a real Postgres, so Docker must be running. They use a separate `calls_test` database (created automatically) on the compose Postgres, published on `localhost:5433`.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
docker compose up -d db
pytest
```