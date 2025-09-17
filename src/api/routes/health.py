import time
import psutil
import os
from datetime import datetime
from typing import Dict, Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.lib.database import DatabaseHealthCheck

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    timestamp: datetime
    version: str
    dependencies: Dict[str, Dict[str, Any]]
    metrics: Dict[str, Any]
    build_info: Dict[str, Any]


class DependencyHealth(BaseModel):
    status: str
    response_time_ms: float
    message: str = None


@router.get("/health", response_model=HealthResponse)
async def get_health() -> HealthResponse:
    """Get comprehensive health status of the service and its dependencies"""

    start_time = time.time()
    dependencies = {}
    overall_status = "healthy"

    # Check database health
    try:
        db_start = time.time()
        db_health = await DatabaseHealthCheck.check()
        db_time = (time.time() - db_start) * 1000

        dependencies["database"] = {
            "status": "healthy" if db_health["status"] == "healthy" else "unhealthy",
            "response_time_ms": round(db_time, 2),
            "details": db_health
        }

        if db_health["status"] != "healthy":
            overall_status = "degraded"

    except Exception as e:
        dependencies["database"] = {
            "status": "unhealthy",
            "response_time_ms": 0,
            "error": str(e)
        }
        overall_status = "unhealthy"

    # Check Redis health
    try:
        redis_start = time.time()
        # TODO: Implement Redis health check when Redis client is available
        redis_time = (time.time() - redis_start) * 1000

        dependencies["redis"] = {
            "status": "healthy",  # Mock for now
            "response_time_ms": round(redis_time, 2)
        }

    except Exception as e:
        dependencies["redis"] = {
            "status": "unhealthy",
            "response_time_ms": 0,
            "error": str(e)
        }
        overall_status = "degraded"

    # Check Vault health
    try:
        vault_start = time.time()
        # TODO: Implement Vault health check when Vault client is available
        vault_time = (time.time() - vault_start) * 1000

        dependencies["vault"] = {
            "status": "healthy",  # Mock for now
            "response_time_ms": round(vault_time, 2)
        }

    except Exception as e:
        dependencies["vault"] = {
            "status": "unhealthy",
            "response_time_ms": 0,
            "error": str(e)
        }
        overall_status = "degraded"

    # Collect system metrics
    try:
        process = psutil.Process()
        memory_info = process.memory_info()

        metrics = {
            "uptime_seconds": round(time.time() - process.create_time(), 2),
            "memory_usage_mb": round(memory_info.rss / 1024 / 1024, 2),
            "active_sessions": 0,  # TODO: Get from session manager
            "alerts_processed_total": 0  # TODO: Get from metrics collector
        }
    except Exception as e:
        metrics = {
            "uptime_seconds": 0,
            "memory_usage_mb": 0,
            "active_sessions": 0,
            "alerts_processed_total": 0,
            "error": str(e)
        }

    # Build info
    build_info = {
        "git_commit": os.getenv("GIT_COMMIT", "unknown"),
        "build_timestamp": os.getenv("BUILD_TIMESTAMP", "unknown"),
        "environment": os.getenv("ENVIRONMENT", "development")
    }

    return HealthResponse(
        status=overall_status,
        timestamp=datetime.utcnow(),
        version=os.getenv("APP_VERSION", "0.1.0"),
        dependencies=dependencies,
        metrics=metrics,
        build_info=build_info
    )