import pytest
from httpx import AsyncClient
from fastapi.testclient import TestClient

from src.api.main import app


class TestReportsContract:
    """Contract tests for POST /analysis/{sessionId}/reports endpoint"""

    @pytest.mark.asyncio
    async def test_post_analysis_reports_triggers_generation(self):
        """Test that POST /analysis/{sessionId}/reports triggers report generation"""
        session_id = "test-session-123"
        payload = {
            "format": "markdown",
            "delivery": {
                "slack": {
                    "channel": "#alerts",
                    "mention_users": ["@oncall"]
                },
                "email": {
                    "recipients": ["team@company.com"],
                    "priority": "high"
                }
            },
            "sections": ["summary", "root_cause", "recommendations", "timeline"]
        }

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                f"/analysis/{session_id}/reports",
                json=payload,
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 202
        assert "application/json" in response.headers["content-type"]

        response_data = response.json()
        assert "report_id" in response_data
        assert "status" in response_data
        assert "estimated_completion" in response_data
        assert response_data["status"] == "generating"

    @pytest.mark.asyncio
    async def test_get_analysis_reports_lists_generated_reports(self):
        """Test that GET /analysis/{sessionId}/reports lists all reports"""
        session_id = "test-session-456"

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                f"/analysis/{session_id}/reports",
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 200
        response_data = response.json()

        assert "reports" in response_data
        assert isinstance(response_data["reports"], list)

        if response_data["reports"]:
            report = response_data["reports"][0]
            assert "report_id" in report
            assert "format" in report
            assert "status" in report
            assert "created_at" in report
            assert "delivery_status" in report

    @pytest.mark.asyncio
    async def test_post_reports_validates_format(self):
        """Test that report generation validates format parameter"""
        session_id = "test-session-789"
        payload = {
            "format": "invalid-format",
            "delivery": {"slack": {"channel": "#alerts"}}
        }

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                f"/analysis/{session_id}/reports",
                json=payload,
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 422
        error_detail = response.json()["detail"]
        assert "format" in str(error_detail).lower()

    @pytest.mark.asyncio
    async def test_post_reports_requires_delivery_config(self):
        """Test that report generation requires delivery configuration"""
        session_id = "test-session-abc"
        payload = {
            "format": "markdown",
            "sections": ["summary"]
        }

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                f"/analysis/{session_id}/reports",
                json=payload,
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 422
        error_detail = response.json()["detail"]
        assert "delivery" in str(error_detail).lower()

    @pytest.mark.asyncio
    async def test_post_reports_session_not_found(self):
        """Test that report generation fails for non-existent session"""
        session_id = "non-existent-session"
        payload = {
            "format": "markdown",
            "delivery": {"slack": {"channel": "#alerts"}}
        }

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                f"/analysis/{session_id}/reports",
                json=payload,
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 404
        assert response.json()["detail"] == "Analysis session not found"

    @pytest.mark.asyncio
    async def test_post_reports_analysis_not_completed(self):
        """Test that report generation requires completed analysis"""
        session_id = "incomplete-analysis-session"
        payload = {
            "format": "markdown",
            "delivery": {"slack": {"channel": "#alerts"}}
        }

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                f"/analysis/{session_id}/reports",
                json=payload,
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 409
        assert "analysis not completed" in response.json()["detail"].lower()