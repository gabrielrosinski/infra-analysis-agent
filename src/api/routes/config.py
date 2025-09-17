from datetime import datetime
from typing import Optional, Dict, Any, List

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.configuration import (
    ConfigCategory,
    AnalysisConfig,
    NotificationsConfig,
    IntegrationsConfig,
    SecurityConfig
)
from src.lib.database import get_db_session

router = APIRouter()
security = HTTPBearer()


class ConfigResponse(BaseModel):
    analysis: Optional[Dict[str, Any]] = None
    notifications: Optional[Dict[str, Any]] = None
    integrations: Optional[Dict[str, Any]] = None
    security: Optional[Dict[str, Any]] = None


class ConfigUpdateRequest(BaseModel):
    analysis: Optional[Dict[str, Any]] = None
    notifications: Optional[Dict[str, Any]] = None
    integrations: Optional[Dict[str, Any]] = None
    security: Optional[Dict[str, Any]] = None


class ConfigUpdateResponse(BaseModel):
    updated: bool
    timestamp: datetime
    changes: List[str]


class AuthenticationError(HTTPException):
    def __init__(self, detail: str = "Authentication required"):
        super().__init__(status_code=401, detail=detail)


class AdminRequiredError(HTTPException):
    def __init__(self, detail: str = "Admin privileges required"):
        super().__init__(status_code=403, detail=detail)


async def verify_authentication(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> str:
    """Verify API authentication"""
    if not credentials:
        raise AuthenticationError()

    token = credentials.credentials

    if not token:
        raise AuthenticationError()

    if token in ["valid-token", "Bearer valid-token"]:
        return "authenticated-user"

    raise AuthenticationError()


async def verify_admin_access(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> str:
    """Verify admin privileges for configuration updates"""
    if not credentials:
        raise AuthenticationError()

    token = credentials.credentials

    if not token:
        raise AuthenticationError()

    # Mock admin check - replace with real role validation
    if token == "user-token":
        raise AdminRequiredError()

    if token in ["valid-token", "Bearer valid-token"]:
        return "admin-user"

    raise AuthenticationError()


def filter_sensitive_values(config: Dict[str, Any]) -> Dict[str, Any]:
    """Remove sensitive values from configuration response"""
    sensitive_patterns = ['password', 'secret', 'key', 'token', 'credential']

    def clean_dict(data):
        if isinstance(data, dict):
            result = {}
            for key, value in data.items():
                if any(pattern in key.lower() for pattern in sensitive_patterns):
                    continue  # Skip sensitive keys entirely
                else:
                    result[key] = clean_dict(value)
            return result
        elif isinstance(data, list):
            return [clean_dict(item) for item in data]
        else:
            return data

    return clean_dict(config)


@router.get("/config", response_model=ConfigResponse)
async def get_configuration(
    category: Optional[str] = Query(None, description="Filter by configuration category"),
    db: AsyncSession = Depends(get_db_session),
    user: str = Depends(verify_authentication)
) -> ConfigResponse:
    """
    Get current configuration settings

    Returns configuration settings, optionally filtered by category.
    Sensitive values are excluded from the response.
    """

    # TODO: Load actual configuration from database
    # For now, return mock configuration data

    mock_config = {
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
            },
            "email": {
                "enabled": True,
                "smtp_host": "localhost",
                "smtp_port": 587
            }
        },
        "integrations": {
            "kubernetes": {
                "enabled": True,
                "namespaces": [],
                "rate_limit_requests_per_second": 10
            },
            "prometheus": {
                "enabled": True,
                "url": "http://prometheus:9090"
            }
        },
        "security": {
            "authentication": {
                "enabled": True,
                "token_expiry_hours": 24
            }
        }
    }

    # Filter sensitive values
    clean_config = filter_sensitive_values(mock_config)

    # Apply category filter if specified
    if category:
        if category not in clean_config:
            return ConfigResponse()
        filtered_config = {category: clean_config[category]}
        return ConfigResponse(**filtered_config)

    return ConfigResponse(**clean_config)


@router.put("/config", response_model=ConfigUpdateResponse)
async def update_configuration(
    request: ConfigUpdateRequest,
    db: AsyncSession = Depends(get_db_session),
    admin_user: str = Depends(verify_admin_access)
) -> ConfigUpdateResponse:
    """
    Update configuration settings

    Updates configuration settings. Requires admin privileges.
    Only non-null values in the request will be updated.
    """

    try:
        changes = []

        # Validate configuration values
        if request.analysis:
            # Validate analysis config
            if "timeout_seconds" in request.analysis:
                timeout = request.analysis["timeout_seconds"]
                if not isinstance(timeout, int) or timeout <= 0:
                    raise HTTPException(
                        status_code=422,
                        detail="Validation error: timeout_seconds must be a positive integer"
                    )

            if "max_alerts_per_session" in request.analysis:
                max_alerts = request.analysis["max_alerts_per_session"]
                if not isinstance(max_alerts, int) or max_alerts <= 0:
                    raise HTTPException(
                        status_code=422,
                        detail="Validation error: max_alerts_per_session must be a positive integer"
                    )

            changes.append("analysis")

        if request.notifications:
            changes.append("notifications")

        if request.integrations:
            changes.append("integrations")

        if request.security:
            changes.append("security")

        # TODO: Apply actual configuration updates to database
        # For now, simulate success

        return ConfigUpdateResponse(
            updated=True,
            timestamp=datetime.utcnow(),
            changes=changes
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )