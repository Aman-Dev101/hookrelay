import asyncio
from datetime import timedelta

import aiohttp
from sqlalchemy import func, select
import logging

from app.database import SessionLocal
from app.models import Attempt, Event, Receiver
import json
import time

from yarl import URL

from app.security import PublicResolver, is_blocked_ip, sign

MAX_ATTEMPTS = 5


async def claim_events():
    async with SessionLocal() as session, session.begin():
        query = (
            select(Event)
            .where(Event.status == "pending", Event.next_attempt_at <= func.now())
            .order_by(Event.next_attempt_at)
            .limit(10)
            .with_for_update(skip_locked=True)
        )
        events = (await session.scalars(query)).all()
        for event in events:
            # Hide from other workers; it returns if this one crashes
            event.next_attempt_at = func.now() + timedelta(seconds=60)
    return [event.id for event in events]

def next_state(attempts, status_code):
    if status_code and 200 <= status_code < 300:
        return "delivered", None
    if attempts >= MAX_ATTEMPTS:
        return "dead", None
    return "pending", 10 * 2 ** (attempts - 1)
async def deliver(http, event_id):
    async with SessionLocal() as session:
        event = await session.get(Event, event_id)
        receiver = await session.get(Receiver, event.receiver_id)
        status_code, error = None, None
        body = json.dumps(event.payload).encode()
        timestamp = str(int(time.time()))
        headers = {
            "Content-Type": "application/json",
            "X-HookRelay-Timestamp": timestamp,
            "X-HookRelay-Signature": sign(receiver.secret, timestamp, body),
        }
        if is_blocked_ip(URL(receiver.url).host):
            error = "BlockedAddress"
        else:
            try:
                async with http.post(
                    receiver.url, data=body, headers=headers, allow_redirects=False
                ) as response:
                    status_code = response.status
            except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                error = type(exc).__name__

        event.attempts += 1
        event.status, delay = next_state(event.attempts, status_code)
        if delay:
            event.next_attempt_at = func.now() + timedelta(seconds=delay)

        session.add(Attempt(event_id=event.id, status_code=status_code, error=error))
        await session.commit()
        print(f"{event.id} -> {event.status} ({status_code or error})")



async def main():
    print("Worker started. Press Ctrl+C to stop.")
    timeout = aiohttp.ClientTimeout(total=10)
    connector = aiohttp.TCPConnector(resolver=PublicResolver())
    async with aiohttp.ClientSession(timeout=timeout, connector=connector) as http:
        while True:
            try:
                ids = await claim_events()
                await asyncio.gather(*(deliver(http, i) for i in ids))
            except Exception:
                logging.exception("Worker loop failed")
                ids = []
            if not ids:
                await asyncio.sleep(5)
if __name__ == "__main__":
    asyncio.run(main())