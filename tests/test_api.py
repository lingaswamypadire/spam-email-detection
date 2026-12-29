"""Comprehensive API and SQLite persistence tests for SpamShield AI."""

from __future__ import annotations

from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from backend.app.database.sqlite import SqliteHistoryRepository
from backend.app.main import create_app


@pytest_asyncio.fixture
async def client(tmp_path: Path):
    db_file = tmp_path / "test_spamshield.db"
    repo = SqliteHistoryRepository(db_path=db_file, max_records=100)
    app = create_app(history_repository=repo)
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
            yield ac


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient) -> None:
    resp = await client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["model_loaded"] is True
    assert data["database_connected"] is True
    assert data["model_name"] == "Support Vector Machine"


@pytest.mark.asyncio
async def test_predict_privacy_redaction_analytics_and_history(client: AsyncClient) -> None:
    ham_resp = await client.post(
        "/api/predict",
        json={
            "subject": "Enron Gas Nomination",
            "body": "Hi Daren, contact alice@enron.com or call account 123456789 regarding meter volumes.",
        },
    )
    assert ham_resp.status_code == 200
    ham_data = ham_resp.json()
    assert ham_data["prediction"] == "Ham"
    assert ham_data["is_spam"] is False
    assert "[redacted-email]" in ham_data["body_preview"]
    assert "[redacted-number]" in ham_data["body_preview"]
    assert "alice@enron.com" not in ham_data["body_preview"]
    assert "123456789" not in ham_data["body_preview"]

    spam_resp = await client.post(
        "/api/predict",
        json={
            "subject": "URGENT WINNER CLAIM NOW",
            "body": "Congratulations! Claim your FREE $5000 cash reward at http://promo.example.com!",
        },
    )
    assert spam_resp.status_code == 200
    spam_data = spam_resp.json()
    assert spam_data["prediction"] == "Spam"
    assert spam_data["is_spam"] is True

    analytics_resp = await client.get("/api/analytics")
    assert analytics_resp.status_code == 200
    analytics = analytics_resp.json()
    assert analytics["total_analyzed"] == 2
    assert analytics["spam_count"] == 1
    assert analytics["ham_count"] == 1
    assert analytics["spam_percentage"] == 50.0

    # History filter and search
    spam_only = await client.get("/api/history", params={"classification": "spam"})
    assert spam_only.status_code == 200
    assert spam_only.json()["total"] == 1
    assert spam_only.json()["items"][0]["prediction"] == "Spam"

    search_match = await client.get("/api/history", params={"search": "Nomination"})
    assert search_match.status_code == 200
    assert search_match.json()["total"] == 1
    assert search_match.json()["items"][0]["prediction"] == "Ham"

    # Clear history
    clear_resp = await client.post("/api/history/clear")
    assert clear_resp.status_code == 200
    assert clear_resp.json() == {"status": "cleared", "deleted_count": 2}

    after_clear = await client.get("/api/history")
    assert after_clear.json()["total"] == 0


@pytest.mark.asyncio
async def test_invalid_inputs_rejected(client: AsyncClient) -> None:
    assert (await client.post("/api/predict", json={"subject": "Hello", "body": "   "})).status_code == 422
    assert (await client.post("/api/predict", json={"subject": "Hello"})).status_code == 422
    assert (
        await client.post("/api/predict", json={"subject": "Too long", "body": "a" * 50001})
    ).status_code == 422
    assert (await client.get("/api/history", params={"classification": "unknown"})).status_code == 422


@pytest.mark.asyncio
async def test_model_metrics_endpoint(client: AsyncClient) -> None:
    resp = await client.get("/api/models/metrics")
    assert resp.status_code == 200
    data = resp.json()
    assert data["best_model"] == "Support Vector Machine"
    assert len(data["models"]) == 4
    assert data["dataset_summary"]["cleaning"]["clean_rows"] == 4992


@pytest.mark.asyncio
async def test_internal_error_does_not_leak_traceback(tmp_path: Path) -> None:
    class BrokenRepo(SqliteHistoryRepository):
        def get_analytics(self) -> dict:
            raise RuntimeError("sensitive internal connection string leaked")

    repo = BrokenRepo(db_path=tmp_path / "broken.db")
    app = create_app(history_repository=repo)
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app, raise_app_exceptions=False)
        async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
            resp = await ac.get("/api/analytics")
            assert resp.status_code == 500
            body = resp.json()
            assert "sensitive internal" not in body["detail"]
            assert body["detail"] == "An internal server error occurred. Please try again later."
