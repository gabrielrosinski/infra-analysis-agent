from datetime import datetime
from enum import Enum
from typing import Dict, Any, Optional, List
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator
from sqlalchemy import Column, String, DateTime, JSON, Text, Integer, Float
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class AnalysisStatus(str, Enum):
    PENDING = "pending"
    ANALYZING = "analyzing"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"


class AnalysisStage(str, Enum):
    INITIALIZATION = "initialization"
    ALERT_CORRELATION = "alert_correlation"
    INFRASTRUCTURE_DISCOVERY = "infrastructure_discovery"
    ROOT_CAUSE_ANALYSIS = "root_cause_analysis"
    REPORT_GENERATION = "report_generation"
    FINALIZATION = "finalization"


class AnalysisSessionModel(BaseModel):
    """Pydantic model for analysis session validation and serialization"""

    id: UUID = Field(default_factory=uuid4)
    status: AnalysisStatus = AnalysisStatus.PENDING
    current_stage: Optional[AnalysisStage] = None
    progress_percentage: float = Field(default=0.0, ge=0.0, le=100.0)
    alerts_count: int = Field(default=0, ge=0)
    estimated_completion: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    timeout_at: datetime
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Analysis configuration
    config: Dict[str, Any] = Field(default_factory=dict)

    # Analysis results
    findings: Dict[str, Any] = Field(default_factory=dict)
    correlations: List[Dict[str, Any]] = Field(default_factory=list)
    infrastructure_components: List[str] = Field(default_factory=list)
    error_message: Optional[str] = None

    @validator('status')
    def validate_status_transition(cls, v, values):
        # Add status transition validation logic here
        return v

    @validator('progress_percentage')
    def validate_progress(cls, v, values):
        if 'status' in values:
            if values['status'] == AnalysisStatus.PENDING and v > 0:
                raise ValueError("Progress must be 0 for pending status")
            elif values['status'] == AnalysisStatus.COMPLETED and v != 100:
                raise ValueError("Progress must be 100 for completed status")
        return v

    @validator('completed_at')
    def validate_completion_time(cls, v, values):
        if v and 'started_at' in values and values['started_at'] and v < values['started_at']:
            raise ValueError("Completion time must be after start time")
        return v

    def can_transition_to(self, new_status: AnalysisStatus) -> bool:
        """Check if transition to new status is valid"""
        valid_transitions = {
            AnalysisStatus.PENDING: [AnalysisStatus.ANALYZING, AnalysisStatus.FAILED],
            AnalysisStatus.ANALYZING: [AnalysisStatus.COMPLETED, AnalysisStatus.FAILED, AnalysisStatus.TIMEOUT],
            AnalysisStatus.COMPLETED: [],
            AnalysisStatus.FAILED: [AnalysisStatus.ANALYZING],  # Allow retry
            AnalysisStatus.TIMEOUT: [AnalysisStatus.ANALYZING]   # Allow retry
        }
        return new_status in valid_transitions.get(self.status, [])

    def get_progress_for_stage(self, stage: AnalysisStage) -> float:
        """Get expected progress percentage for a given stage"""
        stage_progress = {
            AnalysisStage.INITIALIZATION: 10.0,
            AnalysisStage.ALERT_CORRELATION: 30.0,
            AnalysisStage.INFRASTRUCTURE_DISCOVERY: 50.0,
            AnalysisStage.ROOT_CAUSE_ANALYSIS: 80.0,
            AnalysisStage.REPORT_GENERATION: 95.0,
            AnalysisStage.FINALIZATION: 100.0
        }
        return stage_progress.get(stage, 0.0)

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }


class AnalysisProgress(BaseModel):
    """Progress information for analysis session"""

    percentage: float = Field(ge=0.0, le=100.0)
    current_stage: Optional[AnalysisStage] = None
    estimated_completion: Optional[datetime] = None
    stages_completed: List[AnalysisStage] = Field(default_factory=list)
    stage_details: Dict[str, Any] = Field(default_factory=dict)


class AlertsSummary(BaseModel):
    """Summary of alerts in analysis session"""

    total_alerts: int = Field(ge=0)
    by_severity: Dict[str, int] = Field(default_factory=dict)
    by_status: Dict[str, int] = Field(default_factory=dict)
    time_range: Dict[str, Optional[datetime]] = Field(default_factory=dict)
    most_common_labels: Dict[str, int] = Field(default_factory=dict)


class AnalysisSession(Base):
    """SQLAlchemy model for analysis session persistence"""

    __tablename__ = "analysis_sessions"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    status = Column(String(20), nullable=False, index=True, default=AnalysisStatus.PENDING.value)
    current_stage = Column(String(50), nullable=True)
    progress_percentage = Column(Float, nullable=False, default=0.0)
    alerts_count = Column(Integer, nullable=False, default=0)
    estimated_completion = Column(DateTime, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    timeout_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # JSON fields for complex data
    config = Column(JSON, nullable=False, default=dict)
    findings = Column(JSON, nullable=False, default=dict)
    correlations = Column(JSON, nullable=False, default=list)
    infrastructure_components = Column(JSON, nullable=False, default=list)
    error_message = Column(Text, nullable=True)

    def to_model(self) -> AnalysisSessionModel:
        """Convert SQLAlchemy model to Pydantic model"""
        return AnalysisSessionModel(
            id=self.id,
            status=AnalysisStatus(self.status),
            current_stage=AnalysisStage(self.current_stage) if self.current_stage else None,
            progress_percentage=self.progress_percentage,
            alerts_count=self.alerts_count,
            estimated_completion=self.estimated_completion,
            started_at=self.started_at,
            completed_at=self.completed_at,
            timeout_at=self.timeout_at,
            created_at=self.created_at,
            updated_at=self.updated_at,
            config=self.config or {},
            findings=self.findings or {},
            correlations=self.correlations or [],
            infrastructure_components=self.infrastructure_components or [],
            error_message=self.error_message
        )

    @classmethod
    def from_model(cls, session_model: AnalysisSessionModel) -> "AnalysisSession":
        """Create SQLAlchemy model from Pydantic model"""
        return cls(
            id=session_model.id,
            status=session_model.status.value,
            current_stage=session_model.current_stage.value if session_model.current_stage else None,
            progress_percentage=session_model.progress_percentage,
            alerts_count=session_model.alerts_count,
            estimated_completion=session_model.estimated_completion,
            started_at=session_model.started_at,
            completed_at=session_model.completed_at,
            timeout_at=session_model.timeout_at,
            created_at=session_model.created_at,
            updated_at=session_model.updated_at,
            config=session_model.config,
            findings=session_model.findings,
            correlations=session_model.correlations,
            infrastructure_components=session_model.infrastructure_components,
            error_message=session_model.error_message
        )