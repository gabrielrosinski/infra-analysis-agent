import pytest
from httpx import AsyncClient
from fastapi.testclient import TestClient

from src.api.main import app


class TestAnalysisContract:
    """Contract tests for GET /analysis/{sessionId} endpoint"""

    @pytest.mark.asyncio
    async def test_get_analysis_session_returns_status(self):
        """Test that GET /analysis/{sessionId} returns session status"""
        session_id = "test-session-123"

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                f"/analysis/{session_id}",
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 200
        assert "application/json" in response.headers["content-type"]

        response_data = response.json()
        assert "session_id" in response_data
        assert "status" in response_data
        assert "created_at" in response_data
        assert "alerts_count" in response_data
        assert response_data["session_id"] == session_id
        assert response_data["status"] in ["pending", "analyzing", "completed", "failed"]

    @pytest.mark.asyncio
    async def test_get_analysis_session_includes_progress(self):
        """Test that analysis session includes progress information"""
        session_id = "test-session-456"

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                f"/analysis/{session_id}",
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 200
        response_data = response.json()

        assert "progress" in response_data
        progress = response_data["progress"]
        assert "percentage" in progress
        assert "current_stage" in progress
        assert "estimated_completion" in progress
        assert 0 <= progress["percentage"] <= 100

    @pytest.mark.asyncio
    async def test_get_analysis_session_not_found(self):
        """Test that non-existent session returns 404"""
        session_id = "non-existent-session"

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                f"/analysis/{session_id}",
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 404
        assert response.json()["detail"] == "Analysis session not found"

    @pytest.mark.asyncio
    async def test_get_analysis_session_requires_authentication(self):
        """Test that analysis endpoint requires authentication"""
        session_id = "test-session-789"

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(f"/analysis/{session_id}")

        assert response.status_code == 401
        assert response.json()["detail"] == "Authentication required"

    @pytest.mark.asyncio
    async def test_get_analysis_session_includes_alerts_summary(self):
        """Test that analysis session includes alerts summary"""
        session_id = "test-session-with-alerts"

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                f"/analysis/{session_id}",
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 200
        response_data = response.json()

        assert "alerts_summary" in response_data
        summary = response_data["alerts_summary"]
        assert "total_alerts" in summary
        assert "by_severity" in summary
        assert "by_status" in summary
        assert isinstance(summary["by_severity"], dict)
        assert isinstance(summary["by_status"], dict)