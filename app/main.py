from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl

app = FastAPI(title="HookRelay")

receivers: dict[UUID, str] = {}
events: dict[UUID, dict] = {}


class ReceiverIn(BaseModel):
    url: HttpUrl


class EventIn(BaseModel):
    receiver_id: UUID
    payload: dict


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/receivers", status_code=201)
async def create_receiver(body: ReceiverIn):
    receiver_id = uuid4()
    receivers[receiver_id] = str(body.url)
    return {"id": receiver_id, "url": str(body.url)}


@app.post("/events", status_code=202)
async def create_event(body: EventIn):
    if body.receiver_id not in receivers:
        raise HTTPException(status_code=404, detail="Receiver not found")
    event_id = uuid4()
    events[event_id] = {**body.model_dump(), "status": "pending"}
    return {"id": event_id, "status": "pending"}