import hashlib
import hmac
import ipaddress
import os
import secrets

from aiohttp.resolver import ThreadedResolver
from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

api_key_header = APIKeyHeader(name="X-API-Key")


def require_api_key(key: str = Security(api_key_header)):
    if not secrets.compare_digest(key.encode(), os.environ["API_KEY"].encode()):
        raise HTTPException(status_code=401, detail="Invalid API key")


def sign(secret: str, timestamp: str, body: bytes) -> str:
    message = timestamp.encode() + b"." + body
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def is_blocked_ip(host: str) -> bool:
    try:
        return not ipaddress.ip_address(host).is_global
    except ValueError:  # a domain name, checked after DNS lookup
        return False


class PublicResolver(ThreadedResolver):
    async def resolve(self, host, *args, **kwargs):
        results = await super().resolve(host, *args, **kwargs)
        if any(is_blocked_ip(r["host"]) for r in results):
            raise OSError("Blocked internal address")
        return results