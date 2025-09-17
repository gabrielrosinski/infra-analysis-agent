from datetime import datetime, timedelta
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Depends, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from src.models.alert import PrometheusWebhookPayload
from src.lib.database import get_db_session
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()
security = HTTPBearer()


class WebhookResponse(BaseModel):
    session_id: str
    status: str
    message: str = None


class AuthenticationError(HTTPException):
    def __init__(self, detail: str = "Authentication required"):
        super().__init__(status_code=401, detail=detail)


class ValidationError(HTTPException):
    def __init__(self, detail: str = "Validation error"):
        super().__init__(status_code=422, detail=detail)


async def verify_authentication(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> str:
    """Verify webhook authentication"""
    if not credentials:
        raise AuthenticationError()

    token = credentials.credentials

    # TODO: Implement proper token validation with Vault/JWT
    # For now, simple validation
    if not token or token == "invalid-token":
        raise AuthenticationError()

    # Mock validation - replace with real authentication
    if token in ["valid-token", "Bearer valid-token"]:
        return "authenticated-user"

    raise AuthenticationError()


@router.post("/alerts/webhook", response_model=WebhookResponse)
async def webhook_handler(
    payload: PrometheusWebhookPayload,
    db: AsyncSession = Depends(get_db_session),
    user: str = Depends(verify_authentication)
) -> WebhookResponse:
    """
    Handle incoming Prometheus AlertManager webhook payloads

    This endpoint receives alert notifications from Prometheus AlertManager,
    validates the payload, and triggers the analysis pipeline.
    """

    try:
        # Validate payload structure
        if not payload.alerts:
            raise ValidationError("Alerts list cannot be empty")

        # Generate new analysis session
        session_id = str(uuid4())

        # TODO: Store alerts in database and trigger analysis pipeline
        # For now, return success response

        # Determine response based on alert status
        if payload.status == "firing":
            status = "accepted"
            message = f"Accepted {len(payload.alerts)} firing alerts for analysis"
        elif payload.status == "resolved":
            status = "accepted"
            message = f"Accepted {len(payload.alerts)} resolved alerts for correlation"
        else:
            status = "accepted"
            message = f"Accepted {len(payload.alerts)} alerts with status {payload.status}"

        return WebhookResponse(
            session_id=session_id,
            status=status,
            message=message
        )

    except ValidationError:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )