import pytest
from httpx import AsyncClient
from fastapi.testclient import TestClient

from src.api.main import app


class TestWebhookContract:
    """Contract tests for POST /alerts/webhook endpoint"""

    @pytest.mark.asyncio
    async def test_webhook_accepts_prometheus_alert_payload(self):
        """Test that webhook accepts valid Prometheus AlertManager payload"""
        payload = {
            "version": "4",
            "groupKey": "{}:{alertname=\"HighMemoryUsage\"}",
            "status": "firing",
            "receiver": "web.hook",
            "groupLabels": {"alertname": "HighMemoryUsage"},
            "commonLabels": {
                "alertname": "HighMemoryUsage",
                "instance": "localhost:9090",
                "job": "prometheus",
                "severity": "warning"
            },
            "commonAnnotations": {
                "description": "Memory usage is above 80%",
                "summary": "High memory usage detected"
            },
            "externalURL": "http://prometheus:9093",
            "alerts": [
                {
                    "status": "firing",
                    "labels": {
                        "alertname": "HighMemoryUsage",
                        "instance": "localhost:9090",
                        "job": "prometheus",
                        "severity": "warning"
                    },
                    "annotations": {
                        "description": "Memory usage is above 80%",
                        "summary": "High memory usage detected"
                    },
                    "startsAt": "2023-01-01T00:00:00.000Z",
                    "endsAt": "0001-01-01T00:00:00Z",
                    "generatorURL": "http://prometheus:9090/graph"
                }
            ]
        }

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post("/alerts/webhook", json=payload)

        assert response.status_code == 202
        assert "application/json" in response.headers["content-type"]

        response_data = response.json()
        assert "session_id" in response_data
        assert "status" in response_data
        assert response_data["status"] == "accepted"

    @pytest.mark.asyncio
    async def test_webhook_requires_authentication(self):
        """Test that webhook requires valid authentication"""
        payload = {"alerts": []}

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post("/alerts/webhook", json=payload)

        assert response.status_code == 401
        assert response.json()["detail"] == "Authentication required"

    @pytest.mark.asyncio
    async def test_webhook_validates_payload_structure(self):
        """Test that webhook validates AlertManager payload structure"""
        invalid_payload = {"invalid": "payload"}

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                "/alerts/webhook",
                json=invalid_payload,
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 422
        assert "validation error" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_webhook_handles_resolved_alerts(self):
        """Test that webhook handles resolved status alerts"""
        payload = {
            "version": "4",
            "status": "resolved",
            "alerts": [
                {
                    "status": "resolved",
                    "labels": {"alertname": "TestAlert"},
                    "startsAt": "2023-01-01T00:00:00.000Z",
                    "endsAt": "2023-01-01T01:00:00.000Z"
                }
            ]
        }

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                "/alerts/webhook",
                json=payload,
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 202
        response_data = response.json()
        assert response_data["status"] == "accepted"