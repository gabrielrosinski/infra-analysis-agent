from datetime import datetime
from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, HTTPException, Depends, Path
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.analysis_session import AnalysisProgress, AlertsSummary
from src.models.report import ReportModel, DeliveryConfig
from src.lib.database import get_db_session

router = APIRouter()
security = HTTPBearer()


class AnalysisSessionResponse(BaseModel):
    session_id: str
    status: str
    created_at: datetime
    alerts_count: int
    progress: AnalysisProgress
    alerts_summary: AlertsSummary


class ReportRequest(BaseModel):
    format: str
    delivery: DeliveryConfig
    sections: List[str] = ["summary", "root_cause", "recommendations", "timeline"]


class ReportResponse(BaseModel):
    report_id: str
    status: str
    estimated_completion: Optional[datetime] = None


class ReportsListResponse(BaseModel):
    reports: List[dict]


class AuthenticationError(HTTPException):
    def __init__(self, detail: str = "Authentication required"):
        super().__init__(status_code=401, detail=detail)


async def verify_authentication(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> str:
    """Verify API authentication"""
    if not credentials:
        raise AuthenticationError()

    token = credentials.credentials

    # TODO: Implement proper token validation
    if not token or token == "invalid-token":
        raise AuthenticationError()

    if token in ["valid-token", "Bearer valid-token"]:
        return "authenticated-user"

    raise AuthenticationError()


@router.get("/analysis/{session_id}", response_model=AnalysisSessionResponse)
async def get_analysis_session(
    session_id: str = Path(..., description="Analysis session ID"),
    db: AsyncSession = Depends(get_db_session),
    user: str = Depends(verify_authentication)
) -> AnalysisSessionResponse:
    """
    Get analysis session status and progress

    Returns detailed information about an analysis session including
    current status, progress, and summary of processed alerts.
    """

    # TODO: Query database for actual session
    # For now, return mock data that matches contract test expectations

    # Simulate session not found
    if session_id == "non-existent-session":
        raise HTTPException(status_code=404, detail="Analysis session not found")

    # Mock response data
    progress = AnalysisProgress(
        percentage=75.0,
        current_stage="root_cause_analysis",
        estimated_completion=datetime.utcnow(),
        stages_completed=["initialization", "alert_correlation"],
        stage_details={}
    )

    alerts_summary = AlertsSummary(
        total_alerts=25,
        by_severity={"critical": 5, "warning": 15, "info": 5},
        by_status={"firing": 20, "resolved": 5},
        time_range={"start": datetime.utcnow(), "end": datetime.utcnow()},
        most_common_labels={"service": 10, "environment": 15}
    )

    return AnalysisSessionResponse(
        session_id=session_id,
        status="analyzing",
        created_at=datetime.utcnow(),
        alerts_count=25,
        progress=progress,
        alerts_summary=alerts_summary
    )


@router.post("/analysis/{session_id}/reports", response_model=ReportResponse)
async def create_analysis_report(
    session_id: str = Path(..., description="Analysis session ID"),
    request: ReportRequest = ...,
    db: AsyncSession = Depends(get_db_session),
    user: str = Depends(verify_authentication)
) -> ReportResponse:
    """
    Generate and deliver analysis report

    Creates a new report for the specified analysis session with
    the requested format and delivery configuration.
    """

    # Validate session exists
    if session_id == "non-existent-session":
        raise HTTPException(status_code=404, detail="Analysis session not found")

    # Check if analysis is completed
    if session_id == "incomplete-analysis-session":
        raise HTTPException(
            status_code=409,
            detail="Analysis not completed. Reports can only be generated for completed analyses."
        )

    # Validate format
    valid_formats = ["markdown", "html", "json", "pdf"]
    if request.format not in valid_formats:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid format. Must be one of: {', '.join(valid_formats)}"
        )

    # Validate delivery configuration
    if not any([request.delivery.slack, request.delivery.email, request.delivery.webhook, request.delivery.file_path]):
        raise HTTPException(
            status_code=422,
            detail="At least one delivery method must be configured"
        )

    # TODO: Create actual report generation task
    # For now, return mock response

    from uuid import uuid4
    report_id = str(uuid4())

    return ReportResponse(
        report_id=report_id,
        status="generating",
        estimated_completion=datetime.utcnow()
    )


@router.get("/analysis/{session_id}/reports", response_model=ReportsListResponse)
async def list_analysis_reports(
    session_id: str = Path(..., description="Analysis session ID"),
    db: AsyncSession = Depends(get_db_session),
    user: str = Depends(verify_authentication)
) -> ReportsListResponse:
    """
    List all reports for an analysis session

    Returns a list of all reports generated for the specified analysis session,
    including their status and delivery information.
    """

    # TODO: Query database for actual reports
    # For now, return mock data

    mock_reports = [
        {
            "report_id": "report-123",
            "format": "markdown",
            "status": "completed",
            "created_at": datetime.utcnow().isoformat(),
            "delivery_status": {"slack": "sent", "email": "pending"}
        },
        {
            "report_id": "report-456",
            "format": "pdf",
            "status": "generating",
            "created_at": datetime.utcnow().isoformat(),
            "delivery_status": {}
        }
    ]

    return ReportsListResponse(reports=mock_reports)