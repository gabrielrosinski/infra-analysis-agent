import pytest
from httpx import AsyncClient
from fastapi.testclient import TestClient

from src.api.main import app


class TestHealthContract:
    """Contract tests for GET /health endpoint"""

    @pytest.mark.asyncio
    async def test_health_endpoint_returns_status(self):
        """Test that GET /health returns service health status"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get("/health")

        assert response.status_code == 200
        assert "application/json" in response.headers["content-type"]

        response_data = response.json()
        assert "status" in response_data
        assert "timestamp" in response_data
        assert "version" in response_data
        assert "dependencies" in response_data

        assert response_data["status"] in ["healthy", "degraded", "unhealthy"]

    @pytest.mark.asyncio
    async def test_health_endpoint_includes_dependency_checks(self):
        """Test that health endpoint includes dependency status checks"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get("/health")

        assert response.status_code == 200
        response_data = response.json()

        dependencies = response_data["dependencies"]
        assert "database" in dependencies
        assert "redis" in dependencies
        assert "vault" in dependencies

        # Each dependency should have status and response time
        for dep_name, dep_info in dependencies.items():
            assert "status" in dep_info
            assert "response_time_ms" in dep_info
            assert dep_info["status"] in ["healthy", "unhealthy"]
            assert isinstance(dep_info["response_time_ms"], (int, float))

    @pytest.mark.asyncio
    async def test_health_endpoint_no_authentication_required(self):
        """Test that health endpoint is publicly accessible"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get("/health")

        # Health endpoint should be accessible without authentication
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_health_endpoint_includes_system_metrics(self):
        """Test that health endpoint includes basic system metrics"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get("/health")

        assert response.status_code == 200
        response_data = response.json()

        assert "metrics" in response_data
        metrics = response_data["metrics"]

        assert "uptime_seconds" in metrics
        assert "memory_usage_mb" in metrics
        assert "active_sessions" in metrics
        assert "alerts_processed_total" in metrics

        # Validate metric types
        assert isinstance(metrics["uptime_seconds"], (int, float))
        assert isinstance(metrics["memory_usage_mb"], (int, float))
        assert isinstance(metrics["active_sessions"], int)
        assert isinstance(metrics["alerts_processed_total"], int)

    @pytest.mark.asyncio
    async def test_health_endpoint_degraded_when_dependencies_fail(self):
        """Test that health status reflects dependency failures"""
        # This test assumes we can simulate dependency failures
        # In practice, this would require mocking or test configuration

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get("/health")

        # Health endpoint should always respond with 200
        # Status should indicate degraded/unhealthy state when dependencies fail
        assert response.status_code == 200

        response_data = response.json()
        if any(dep["status"] == "unhealthy" for dep in response_data["dependencies"].values()):
            assert response_data["status"] in ["degraded", "unhealthy"]

    @pytest.mark.asyncio
    async def test_health_endpoint_response_time_reasonable(self):
        """Test that health endpoint responds quickly"""
        import time

        async with AsyncClient(app=app, base_url="http://test") as client:
            start_time = time.time()
            response = await client.get("/health")
            end_time = time.time()

        assert response.status_code == 200

        # Health check should complete within 5 seconds
        response_time = end_time - start_time
        assert response_time < 5.0

    @pytest.mark.asyncio
    async def test_health_endpoint_includes_build_info(self):
        """Test that health endpoint includes build and version information"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.get("/health")

        assert response.status_code == 200
        response_data = response.json()

        assert "build_info" in response_data
        build_info = response_data["build_info"]

        assert "git_commit" in build_info
        assert "build_timestamp" in build_info
        assert "environment" in build_info