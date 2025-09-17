from datetime import datetime
from enum import Enum
from typing import Dict, Any, Optional, List
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator
from sqlalchemy import Column, String, DateTime, JSON, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class AlertStatus(str, Enum):
    FIRING = "firing"
    RESOLVED = "resolved"
    PENDING = "pending"


class AlertSeverity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"
    UNKNOWN = "unknown"


class AlertModel(BaseModel):
    """Pydantic model for alert validation and serialization"""

    id: Optional[UUID] = Field(default_factory=uuid4)
    alert_name: str = Field(..., min_length=1, max_length=255)
    status: AlertStatus
    severity: AlertSeverity = AlertSeverity.UNKNOWN
    labels: Dict[str, str] = Field(default_factory=dict)
    annotations: Dict[str, str] = Field(default_factory=dict)
    starts_at: datetime
    ends_at: Optional[datetime] = None
    generator_url: Optional[str] = None
    fingerprint: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @validator('severity', pre=True)
    def validate_severity(cls, v):
        if isinstance(v, str):
            v = v.lower()
            if v in ['critical', 'high']:
                return AlertSeverity.CRITICAL
            elif v in ['warning', 'warn', 'medium']:
                return AlertSeverity.WARNING
            elif v in ['info', 'low']:
                return AlertSeverity.INFO
        return AlertSeverity.UNKNOWN

    @validator('labels')
    def validate_labels(cls, v):
        if not isinstance(v, dict):
            raise ValueError("Labels must be a dictionary")
        for key, value in v.items():
            if not isinstance(key, str) or not isinstance(value, str):
                raise ValueError("Label keys and values must be strings")
        return v

    @validator('annotations')
    def validate_annotations(cls, v):
        if not isinstance(v, dict):
            raise ValueError("Annotations must be a dictionary")
        for key, value in v.items():
            if not isinstance(key, str) or not isinstance(value, str):
                raise ValueError("Annotation keys and values must be strings")
        return v

    @validator('ends_at')
    def validate_end_time(cls, v, values):
        if v and 'starts_at' in values and v < values['starts_at']:
            raise ValueError("End time must be after start time")
        return v

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }


class PrometheusWebhookPayload(BaseModel):
    """Pydantic model for Prometheus AlertManager webhook payload"""

    version: str
    group_key: str = Field(alias="groupKey")
    status: AlertStatus
    receiver: str
    group_labels: Dict[str, str] = Field(alias="groupLabels", default_factory=dict)
    common_labels: Dict[str, str] = Field(alias="commonLabels", default_factory=dict)
    common_annotations: Dict[str, str] = Field(alias="commonAnnotations", default_factory=dict)
    external_url: str = Field(alias="externalURL")
    alerts: List[Dict[str, Any]]

    @validator('alerts')
    def validate_alerts_not_empty(cls, v):
        if not v:
            raise ValueError("Alerts list cannot be empty")
        return v

    class Config:
        allow_population_by_field_name = True


class Alert(Base):
    """SQLAlchemy model for alert persistence"""

    __tablename__ = "alerts"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    alert_name = Column(String(255), nullable=False, index=True)
    status = Column(String(20), nullable=False, index=True)
    severity = Column(String(20), nullable=False, index=True)
    labels = Column(JSON, nullable=False, default=dict)
    annotations = Column(JSON, nullable=False, default=dict)
    starts_at = Column(DateTime, nullable=False, index=True)
    ends_at = Column(DateTime, nullable=True)
    generator_url = Column(Text, nullable=True)
    fingerprint = Column(String(255), nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_model(self) -> AlertModel:
        """Convert SQLAlchemy model to Pydantic model"""
        return AlertModel(
            id=self.id,
            alert_name=self.alert_name,
            status=AlertStatus(self.status),
            severity=AlertSeverity(self.severity),
            labels=self.labels or {},
            annotations=self.annotations or {},
            starts_at=self.starts_at,
            ends_at=self.ends_at,
            generator_url=self.generator_url,
            fingerprint=self.fingerprint,
            created_at=self.created_at,
            updated_at=self.updated_at
        )

    @classmethod
    def from_model(cls, alert_model: AlertModel) -> "Alert":
        """Create SQLAlchemy model from Pydantic model"""
        return cls(
            id=alert_model.id,
            alert_name=alert_model.alert_name,
            status=alert_model.status.value,
            severity=alert_model.severity.value,
            labels=alert_model.labels,
            annotations=alert_model.annotations,
            starts_at=alert_model.starts_at,
            ends_at=alert_model.ends_at,
            generator_url=alert_model.generator_url,
            fingerprint=alert_model.fingerprint,
            created_at=alert_model.created_at,
            updated_at=alert_model.updated_at
        )