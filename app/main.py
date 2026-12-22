from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl

from app.database import SessionLocal, engine
from app.models import Base, Event, Receiver
from fastapi import Depends
from app.security import require_api_key


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="HookRelay", lifespan=lifespan)

class ReceiverIn(BaseModel):
    url: HttpUrl
    


class EventIn(BaseModel):
    receiver_id: UUID
    payload: dict


@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/receivers", status_code=201, dependencies=[Depends(require_api_key)])
async def create_receiver(body: ReceiverIn):
    async with SessionLocal() as session:
        receiver = Receiver(url=str(body.url))
        session.add(receiver)
        await session.commit()
    return {"id": receiver.id, "url": receiver.url,"secret": receiver.secret}


@app.post("/events", status_code=202, dependencies=[Depends(require_api_key)])
async def create_event(body: EventIn):
    async with SessionLocal() as session:
        if await session.get(Receiver, body.receiver_id) is None:
            raise HTTPException(status_code=404, detail="Receiver not found")
        event = Event(receiver_id=body.receiver_id, payload=body.payload)
        session.add(event)
        await session.commit()
    return {"id": event.id, "status": event.status}