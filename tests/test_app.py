import asyncio

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.security import PublicResolver, is_blocked_ip, sign
from app.worker import next_state

client = TestClient(app)


@pytest.mark.parametrize(
    "attempts, code, expected",
    [
        (1, 200, ("delivered", None)),
        (1, 500, ("pending", 10)),
        (3, None, ("pending", 40)),
        (5, 500, ("dead", None)),
    ],
)
def test_next_state(attempts, code, expected):
    assert next_state(attempts, code) == expected


def test_signature_changes_with_body():
    assert sign("s", "1", b"a") != sign("s", "1", b"b")


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.5", "169.254.169.254", "::1"])
def test_internal_ips_are_blocked(ip):
    assert is_blocked_ip(ip)


def test_localhost_name_is_blocked():
    async def resolve():
        await PublicResolver().resolve("localhost", 80)

    with pytest.raises(OSError):
        asyncio.run(resolve())


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_wrong_api_key_is_rejected():
    response = client.post("/receivers", json={}, headers={"X-API-Key": "wrong"})
    assert response.status_code == 401


def test_invalid_url_is_rejected():
    response = client.post(
        "/receivers", json={"url": "abc"}, headers={"X-API-Key": "test-key"}
    )
    assert response.status_code == 422