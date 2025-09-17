from datetime import datetime
from enum import Enum
from typing import Dict, Any, Optional, List
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator
from sqlalchemy import Column, String, DateTime, JSON, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class ReportFormat(str, Enum):
    MARKDOWN = "markdown"
    HTML = "html"
    JSON = "json"
    PDF = "pdf"


class ReportStatus(str, Enum):
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DeliveryStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    RETRY = "retry"


class DeliveryMethod(str, Enum):
    SLACK = "slack"
    EMAIL = "email"
    WEBHOOK = "webhook"
    FILE = "file"


class ReportSection(str, Enum):
    SUMMARY = "summary"
    ROOT_CAUSE = "root_cause"
    RECOMMENDATIONS = "recommendations"
    TIMELINE = "timeline"
    AFFECTED_COMPONENTS = "affected_components"
    METRICS = "metrics"
    LOGS = "logs"


class SlackDeliveryConfig(BaseModel):
    """Configuration for Slack delivery"""

    channel: str = Field(..., min_length=1)
    mention_users: List[str] = Field(default_factory=list)
    thread_ts: Optional[str] = None
    unfurl_links: bool = True
    unfurl_media: bool = True


class EmailDeliveryConfig(BaseModel):
    """Configuration for email delivery"""

    recipients: List[str] = Field(..., min_items=1)
    cc: List[str] = Field(default_factory=list)
    bcc: List[str] = Field(default_factory=list)
    priority: str = Field(default="normal", regex="^(low|normal|high|urgent)$")
    subject_prefix: Optional[str] = None


class WebhookDeliveryConfig(BaseModel):
    """Configuration for webhook delivery"""

    url: str = Field(..., regex=r"^https?://.*")
    method: str = Field(default="POST", regex="^(GET|POST|PUT|PATCH)$")
    headers: Dict[str, str] = Field(default_factory=dict)
    timeout_seconds: int = Field(default=30, ge=1, le=300)


class DeliveryConfig(BaseModel):
    """Unified delivery configuration"""

    slack: Optional[SlackDeliveryConfig] = None
    email: Optional[EmailDeliveryConfig] = None
    webhook: Optional[WebhookDeliveryConfig] = None
    file_path: Optional[str] = None

    @validator('file_path')
    def validate_file_path(cls, v):
        if v and not v.endswith(('.md', '.html', '.json', '.pdf')):
            raise ValueError("File path must have valid extension (.md, .html, .json, .pdf)")
        return v


class ReportModel(BaseModel):
    """Pydantic model for report validation and serialization"""

    id: UUID = Field(default_factory=uuid4)
    analysis_session_id: UUID
    format: ReportFormat
    status: ReportStatus = ReportStatus.GENERATING
    sections: List[ReportSection] = Field(default_factory=list)

    # Report content
    title: Optional[str] = None
    content: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

    # Delivery configuration and tracking
    delivery_config: DeliveryConfig
    delivery_attempts: List[Dict[str, Any]] = Field(default_factory=list)
    delivery_status: Dict[str, DeliveryStatus] = Field(default_factory=dict)

    # Generation details
    generated_by: Optional[str] = None  # AI model or user ID
    generation_time_seconds: Optional[float] = None
    estimated_completion: Optional[datetime] = None
    error_message: Optional[str] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None

    @validator('sections')
    def validate_sections_not_empty(cls, v):
        if not v:
            raise ValueError("Report must include at least one section")
        return v

    @validator('delivery_config')
    def validate_delivery_config_not_empty(cls, v):
        if not any([v.slack, v.email, v.webhook, v.file_path]):
            raise ValueError("At least one delivery method must be configured")
        return v

    @validator('format')
    def validate_format_with_delivery(cls, v, values):
        if 'delivery_config' in values:
            delivery = values['delivery_config']
            if v == ReportFormat.PDF and delivery.slack:
                # PDF reports to Slack should be uploaded as files
                pass
        return v

    def get_delivery_summary(self) -> Dict[str, Any]:
        """Get summary of delivery status across all methods"""
        total_methods = len([m for m in [
            self.delivery_config.slack,
            self.delivery_config.email,
            self.delivery_config.webhook,
            self.delivery_config.file_path
        ] if m])

        sent_count = len([s for s in self.delivery_status.values() if s == DeliveryStatus.SENT])
        failed_count = len([s for s in self.delivery_status.values() if s == DeliveryStatus.FAILED])

        return {
            "total_methods": total_methods,
            "sent": sent_count,
            "failed": failed_count,
            "pending": total_methods - sent_count - failed_count,
            "success_rate": sent_count / total_methods if total_methods > 0 else 0
        }

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }


class DeliveryAttempt(BaseModel):
    """Record of a delivery attempt"""

    method: DeliveryMethod
    status: DeliveryStatus
    timestamp: datetime
    error_message: Optional[str] = None
    response_data: Optional[Dict[str, Any]] = None
    retry_count: int = 0


class Report(Base):
    """SQLAlchemy model for report persistence"""

    __tablename__ = "reports"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    analysis_session_id = Column(
        PostgresUUID(as_uuid=True),
        ForeignKey('analysis_sessions.id'),
        nullable=False,
        index=True
    )
    format = Column(String(20), nullable=False)
    status = Column(String(20), nullable=False, index=True, default=ReportStatus.GENERATING.value)
    sections = Column(JSON, nullable=False, default=list)

    # Report content
    title = Column(String(500), nullable=True)
    content = Column(Text, nullable=True)
    metadata = Column(JSON, nullable=False, default=dict)

    # Delivery configuration and tracking
    delivery_config = Column(JSON, nullable=False)
    delivery_attempts = Column(JSON, nullable=False, default=list)
    delivery_status = Column(JSON, nullable=False, default=dict)

    # Generation details
    generated_by = Column(String(255), nullable=True)
    generation_time_seconds = Column(JSON, nullable=True)  # Using JSON to store float
    estimated_completion = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)

    # Relationship to analysis session
    analysis_session = relationship("AnalysisSession", back_populates="reports")

    def to_model(self) -> ReportModel:
        """Convert SQLAlchemy model to Pydantic model"""
        return ReportModel(
            id=self.id,
            analysis_session_id=self.analysis_session_id,
            format=ReportFormat(self.format),
            status=ReportStatus(self.status),
            sections=[ReportSection(s) for s in (self.sections or [])],
            title=self.title,
            content=self.content,
            metadata=self.metadata or {},
            delivery_config=DeliveryConfig.parse_obj(self.delivery_config),
            delivery_attempts=self.delivery_attempts or [],
            delivery_status={
                k: DeliveryStatus(v) for k, v in (self.delivery_status or {}).items()
            },
            generated_by=self.generated_by,
            generation_time_seconds=self.generation_time_seconds,
            estimated_completion=self.estimated_completion,
            error_message=self.error_message,
            created_at=self.created_at,
            updated_at=self.updated_at,
            completed_at=self.completed_at
        )

    @classmethod
    def from_model(cls, report_model: ReportModel) -> "Report":
        """Create SQLAlchemy model from Pydantic model"""
        return cls(
            id=report_model.id,
            analysis_session_id=report_model.analysis_session_id,
            format=report_model.format.value,
            status=report_model.status.value,
            sections=[s.value for s in report_model.sections],
            title=report_model.title,
            content=report_model.content,
            metadata=report_model.metadata,
            delivery_config=report_model.delivery_config.dict(),
            delivery_attempts=report_model.delivery_attempts,
            delivery_status={k: v.value for k, v in report_model.delivery_status.items()},
            generated_by=report_model.generated_by,
            generation_time_seconds=report_model.generation_time_seconds,
            estimated_completion=report_model.estimated_completion,
            error_message=report_model.error_message,
            created_at=report_model.created_at,
            updated_at=report_model.updated_at,
            completed_at=report_model.completed_at
        )