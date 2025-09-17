import pytest
from httpx import AsyncClient
from fastapi.testclient import TestClient

from src.api.main import app


class TestConfigContract:
    """Contract tests for GET/PUT /config endpoints"""

    @pytest.mark.asyncio
    async def test_get_config_returns_current_settings(self):
        """Test that GET /config returns current configuration"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                "/config",
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 200
        assert "application/json" in response.headers["content-type"]

        response_data = response.json()
        assert "analysis" in response_data
        assert "notifications" in response_data
        assert "integrations" in response_data
        assert "security" in response_data

        # Validate analysis configuration structure
        analysis_config = response_data["analysis"]
        assert "timeout_seconds" in analysis_config
        assert "max_alerts_per_session" in analysis_config
        assert "ai_model_settings" in analysis_config

        # Validate notifications configuration structure
        notifications_config = response_data["notifications"]
        assert "slack" in notifications_config
        assert "email" in notifications_config

    @pytest.mark.asyncio
    async def test_get_config_supports_category_filtering(self):
        """Test that GET /config supports category parameter"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                "/config?category=analysis",
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 200
        response_data = response.json()

        # Should only contain analysis category
        assert "analysis" in response_data
        assert "notifications" not in response_data
        assert "integrations" not in response_data

    @pytest.mark.asyncio
    async def test_put_config_updates_settings(self):
        """Test that PUT /config updates configuration settings"""
        config_update = {
            "analysis": {
                "timeout_seconds": 300,
                "max_alerts_per_session": 1000,
                "ai_model_settings": {
                    "model": "gpt-4",
                    "temperature": 0.1,
                    "max_tokens": 2000
                }
            },
            "notifications": {
                "slack": {
                    "enabled": True,
                    "default_channel": "#alerts",
                    "rate_limit_per_hour": 50
                }
            }
        }

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.put(
                "/config",
                json=config_update,
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 200
        response_data = response.json()

        assert "updated" in response_data
        assert "timestamp" in response_data
        assert "changes" in response_data
        assert response_data["updated"] is True

    @pytest.mark.asyncio
    async def test_put_config_validates_settings(self):
        """Test that PUT /config validates configuration values"""
        invalid_config = {
            "analysis": {
                "timeout_seconds": -1,  # Invalid negative value
                "max_alerts_per_session": "invalid"  # Invalid type
            }
        }

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.put(
                "/config",
                json=invalid_config,
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 422
        error_detail = response.json()["detail"]
        assert "validation error" in str(error_detail).lower()

    @pytest.mark.asyncio
    async def test_config_endpoints_require_authentication(self):
        """Test that config endpoints require authentication"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            get_response = await client.get("/config")
            put_response = await client.put("/config", json={})

        assert get_response.status_code == 401
        assert put_response.status_code == 401
        assert get_response.json()["detail"] == "Authentication required"
        assert put_response.json()["detail"] == "Authentication required"

    @pytest.mark.asyncio
    async def test_put_config_requires_admin_role(self):
        """Test that PUT /config requires admin privileges"""
        config_update = {"analysis": {"timeout_seconds": 120}}

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.put(
                "/config",
                json=config_update,
                headers={"Authorization": "Bearer user-token"}  # Non-admin token
            )

        assert response.status_code == 403
        assert response.json()["detail"] == "Admin privileges required"

    @pytest.mark.asyncio
    async def test_get_config_excludes_sensitive_values(self):
        """Test that GET /config excludes sensitive configuration values"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get(
                "/config",
                headers={"Authorization": "Bearer valid-token"}
            )

        assert response.status_code == 200
        response_data = response.json()

        # Ensure sensitive values are not exposed
        config_str = str(response_data)
        assert "password" not in config_str.lower()
        assert "secret" not in config_str.lower()
        assert "token" not in config_str.lower()
        assert "key" not in config_str.lower()