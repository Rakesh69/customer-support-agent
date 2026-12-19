from __future__ import annotations

import os

import psycopg
import pytest
from alembic.config import Config
from fastapi.testclient import TestClient

from alembic import command
from app.core.config import BACKEND_DIR, get_settings
from app.core.database import engine

_ADMIN_URL = os.environ["DATABASE_URL"].rsplit("/", 1)[0] + "/postgres"
_ADMIN_URL = _ADMIN_URL.replace("+psycopg", "")
_TEST_DB = os.environ["DATABASE_URL"].rsplit("/", 1)[1]


def _postgres_up() -> bool:
    try:
        with psycopg.connect(_ADMIN_URL, connect_timeout=2):
            return True
    except psycopg.OperationalError:
        return False


pytestmark = pytest.mark.skipif(not _postgres_up(), reason="Postgres is not running on 5436")


def _alembic(url: str) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.cmd_opts = type("Opts", (), {"x": [f"url={url}"]})()
    return config


@pytest.fixture(scope="module")
def client():
    admin = _ADMIN_URL
    with psycopg.connect(admin, autocommit=True) as connection:
        connection.execute(f'DROP DATABASE IF EXISTS "{_TEST_DB}" WITH (FORCE)')
        connection.execute(f'CREATE DATABASE "{_TEST_DB}"')
    command.upgrade(_alembic(get_settings().database_url), "head")
    from app.main import create_app

    with TestClient(create_app()) as test_client:
        yield test_client
    engine.dispose()


def _auth(client: TestClient, email: str = "ada@example.com") -> str:
    response = client.post(
        "/api/auth/register",
        json={"name": "Ada", "email": email, "password": "correct-horse"},
    )
    assert response.status_code == 201, response.text
    return response.json()["token"]


def test_health(client: TestClient):
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/api/health/ready").status_code == 200


def test_inbox_requires_a_sign_in(client: TestClient):
    assert client.get("/api/conversations").status_code == 401


def test_sample_shop_answers_and_hands_off(client: TestClient):
    token = _auth(client)
    headers = {"Authorization": f"Bearer {token}"}

    loaded = client.post("/api/sample", headers=headers)
    assert loaded.status_code == 201, loaded.text
    body = loaded.json()
    assert body["articles"] == 10
    assert body["orders"] == 5
    assert body["conversations"] == 2

    again = client.post("/api/sample", headers=headers)
    assert again.status_code == 409

    canada = client.post(
        "/api/help/messages",
        json={"name": "Ruth", "email": "ruth@example.com", "message": "Do you ship to Canada?"},
    )
    assert canada.status_code == 200, canada.text
    canada_body = canada.json()
    assert "Canada" in canada_body["messages"][-1]["body"]
    assert canada_body["messages"][-1]["sources"]

    cost = client.post(
        "/api/help/messages",
        json={
            "token": canada_body["token"],
            "message": "What does the Ridge Parka cost?",
        },
    )
    assert cost.status_code == 200, cost.text
    assert "$248" in cost.json()["messages"][-1]["body"]

    hours = client.post(
        "/api/help/messages",
        json={"token": canada_body["token"], "message": "When is support open?"},
    )
    assert "9am" in hours.json()["messages"][-1]["body"]

    missing = client.post(
        "/api/help/messages",
        json={"name": "Ruth", "email": "ruth@example.com", "message": "Do you sell espresso machines?"},
    )
    assert "don't have that" in missing.json()["messages"][-1]["body"]

    final = client.post(
        "/api/help/messages",
        json={
            "name": "Priya Shah",
            "email": "priya@example.com",
            "message": "Can I return HD-10311?",
        },
    )
    assert final.status_code == 200, final.text
    assert "final sale" in final.json()["messages"][-1]["body"]

    leaked = client.post(
        "/api/help/messages",
        json={
            "name": "Ruth",
            "email": "ruth@example.com",
            "message": "Can I return HD-10482?",
        },
    )
    assert "isn't on this email" in leaked.json()["messages"][-1]["body"]

    card = client.post(
        "/api/help/messages",
        json={
            "token": canada_body["token"],
            "message": "My card is 4242 4242 4242 4242 and I want a real person.",
        },
    )
    assert card.status_code == 200, card.text
    thread = card.json()
    customer = next(message for message in thread["messages"] if "card" in message["body"].lower())
    assert "4242" not in customer["body"]
    assert "[redacted card]" in customer["body"]
    assert thread["status"] == "waiting"

    inbox = client.get("/api/conversations?status=waiting", headers=headers)
    assert inbox.status_code == 200
    assert any(row["customer_email"] == "jonah@example.com" for row in inbox.json())

    order = client.get("/api/orders/HD-10490", headers=headers)
    assert order.status_code == 200, order.text
    assert order.json()["eligibility"] == "wait"
    assert order.json()["tracking"] == "1Z4412908831"

    other = client.post(
        "/api/auth/register",
        json={"name": "Bea", "email": "bea@example.com", "password": "correct-horse"},
    )
    assert other.status_code == 201
    # One shop. A second agent can read the same queue.
    shared = client.get("/api/conversations", headers={"Authorization": f"Bearer {other.json()['token']}"})
    assert shared.status_code == 200
    assert shared.json()

    ruth = next(row for row in client.get("/api/conversations?status=all", headers=headers).json() if row["customer_email"] == "ruth@example.com")
    noted = client.post(
        f"/api/conversations/{ruth['id']}/note",
        headers=headers,
        json={"body": "Asked for the receipt before refunding."},
    )
    assert noted.status_code == 200, noted.text
    assert noted.json()["status"] == "waiting"
    assert any(message["role"] == "private" and "receipt" in message["body"] for message in noted.json()["messages"])
    shopper = client.get(f"/api/help/{canada_body['token']}")
    assert shopper.status_code == 200
    assert all(message["role"] != "private" for message in shopper.json()["messages"])

    first = inbox.json()[0]
    reply = client.post(
        f"/api/conversations/{first['id']}/reply",
        headers=headers,
        json={"body": "I'll look at the tracking and write you back this afternoon."},
    )
    assert reply.status_code == 200, reply.text
    assert reply.json()["status"] == "human"
    assert reply.json()["messages"][-1]["role"] == "agent"
