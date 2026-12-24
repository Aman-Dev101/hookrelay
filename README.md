# HookRelay

A webhook delivery service built with Python. It accepts events through a REST API, delivers them to registered URLs, retries failures and records every attempt.

**Live API docs:** https://hookrelay-4ny1.onrender.com/docs
(Free hosting: the first request after a quiet period can take about a minute. Sending requests needs an API key.)

## Features

- Delivery with `asyncio` and `aiohttp`, processing up to 10 events concurrently
- Up to 5 attempts, with exponential backoff (10, 20, 40 and 80 seconds)
- Events that keep failing are marked `dead`
- PostgreSQL as the job queue, using `FOR UPDATE SKIP LOCKED`
- Claimed events become available again if a worker crashes
- HMAC-SHA256 signed payloads
- API key authentication
- Protection against delivery to internal network addresses (SSRF)

## Architecture

```mermaid
flowchart LR
    C[Client] -->|POST /events| A[FastAPI]
    A -->|store| D[(PostgreSQL)]
    W[Async worker] -->|claim pending events| D
    W -->|signed POST| R[Receiver]
    W -->|record attempt| D
```

With Docker Compose, the API and worker run as separate services. On the free hosted version, the worker runs inside the API process.

## Tech stack

Python 3.13, FastAPI, SQLAlchemy (async), PostgreSQL, aiohttp, pytest, Docker, GitHub Actions, Render, Neon

## Run locally

Requires Docker.

```bash
git clone https://github.com/Aman-Dev101/hookrelay.git
cd hookrelay
docker compose up --build
```

Open http://localhost:8000/docs and authorize with `dev-key` (for local use only).

## API

| Method | Path | Body | Purpose |
|---|---|---|---|
| GET | `/health` | none | Health check |
| POST | `/receivers` | `{"url": "https://httpbin.org/post"}` | Register a receiver; returns its `id` and `secret` |
| POST | `/events` | `{"receiver_id": "...", "payload": {}}` | Queue an event |

Both `POST` requests need the `X-API-Key` header.

## Verifying a signature

Each delivery includes `X-HookRelay-Timestamp` and `X-HookRelay-Signature`.

```python
import hashlib
import hmac


def is_valid(secret: str, timestamp: str, body: bytes, signature: str) -> bool:
    message = timestamp.encode() + b"." + body
    expected = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
```

Use the raw request body. Receivers should also reject old timestamps.

## Tests

```bash
pip install -r requirements.txt
pytest -v
```

The tests cover retry decisions, signing, internal address blocking and API authentication. They do not need a running database.

## Design notes and limitations

- Delivery is **at least once**: a receiver may get the same event twice.
- There is no endpoint yet to check an event's status.
- Tables are created at startup; there are no database migrations yet.
- A single API key is shared by all clients.
- On free hosting, retries pause while the service is asleep.

## Performance

Load testing is planned. Results will be added here.
