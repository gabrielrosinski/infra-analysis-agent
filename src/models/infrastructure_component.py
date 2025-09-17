from datetime import datetime
from enum import Enum
from typing import Dict, Any, Optional, List, Set
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator
from sqlalchemy import Column, String, DateTime, JSON, Text, Boolean, ForeignKey, Table
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class ComponentType(str, Enum):
    SERVICE = "service"
    DATABASE = "database"
    CACHE = "cache"
    LOAD_BALANCER = "load_balancer"
    MESSAGE_QUEUE = "message_queue"
    STORAGE = "storage"
    NETWORK = "network"
    CONTAINER = "container"
    POD = "pod"
    NODE = "node"
    CLUSTER = "cluster"
    UNKNOWN = "unknown"


class ComponentStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class DiscoverySource(str, Enum):
    KUBERNETES = "kubernetes"
    DOCKER = "docker"
    AWS = "aws"
    GCP = "gcp"
    AZURE = "azure"
    PROMETHEUS = "prometheus"
    MANUAL = "manual"


# Association table for component dependencies (many-to-many)
component_dependencies = Table(
    'component_dependencies',
    Base.metadata,
    Column('component_id', PostgresUUID(as_uuid=True), ForeignKey('infrastructure_components.id'), primary_key=True),
    Column('depends_on_id', PostgresUUID(as_uuid=True), ForeignKey('infrastructure_components.id'), primary_key=True)
)


class InfrastructureComponentModel(BaseModel):
    """Pydantic model for infrastructure component validation and serialization"""

    id: UUID = Field(default_factory=uuid4)
    name: str = Field(..., min_length=1, max_length=255)
    component_type: ComponentType
    status: ComponentStatus = ComponentStatus.UNKNOWN
    namespace: Optional[str] = None
    cluster: Optional[str] = None
    environment: Optional[str] = None

    # Discovery information
    discovery_source: DiscoverySource
    external_id: Optional[str] = None  # ID in external system (k8s UID, AWS ARN, etc.)

    # Component details
    labels: Dict[str, str] = Field(default_factory=dict)
    annotations: Dict[str, str] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    # Resource information
    resource_usage: Dict[str, Any] = Field(default_factory=dict)
    configuration: Dict[str, Any] = Field(default_factory=dict)

    # Dependencies
    depends_on: List[UUID] = Field(default_factory=list)
    dependents: List[UUID] = Field(default_factory=list)

    # Health and monitoring
    health_checks: List[Dict[str, Any]] = Field(default_factory=list)
    last_seen: datetime = Field(default_factory=datetime.utcnow)

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @validator('labels')
    def validate_labels(cls, v):
        if not isinstance(v, dict):
            raise ValueError("Labels must be a dictionary")
        for key, value in v.items():
            if not isinstance(key, str) or not isinstance(value, str):
                raise ValueError("Label keys and values must be strings")
        return v

    @validator('component_type', pre=True)
    def normalize_component_type(cls, v):
        if isinstance(v, str):
            v = v.lower().replace('-', '_')
            try:
                return ComponentType(v)
            except ValueError:
                return ComponentType.UNKNOWN
        return v

    @validator('depends_on')
    def validate_no_self_dependency(cls, v, values):
        if 'id' in values and values['id'] in v:
            raise ValueError("Component cannot depend on itself")
        return v

    def get_dependency_graph(self) -> Dict[str, List[str]]:
        """Get dependency graph representation"""
        return {
            "dependencies": [str(dep_id) for dep_id in self.depends_on],
            "dependents": [str(dep_id) for dep_id in self.dependents]
        }

    def is_critical_component(self) -> bool:
        """Determine if component is critical based on dependencies"""
        return len(self.dependents) > 5 or any(
            label.lower() in ['critical', 'production', 'core']
            for label in self.labels.values()
        )

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }


class ComponentHealthCheck(BaseModel):
    """Health check information for a component"""

    name: str
    status: ComponentStatus
    message: Optional[str] = None
    last_check: datetime
    check_interval_seconds: int = 30
    timeout_seconds: int = 5
    failure_threshold: int = 3
    consecutive_failures: int = 0


class ComponentDependency(BaseModel):
    """Dependency relationship between components"""

    source_id: UUID
    target_id: UUID
    dependency_type: str = "depends_on"  # depends_on, uses, communicates_with
    weight: float = Field(default=1.0, ge=0.0, le=1.0)  # Strength of dependency
    metadata: Dict[str, Any] = Field(default_factory=dict)


class InfrastructureComponent(Base):
    """SQLAlchemy model for infrastructure component persistence"""

    __tablename__ = "infrastructure_components"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), nullable=False, index=True)
    component_type = Column(String(50), nullable=False, index=True)
    status = Column(String(20), nullable=False, index=True, default=ComponentStatus.UNKNOWN.value)
    namespace = Column(String(255), nullable=True, index=True)
    cluster = Column(String(255), nullable=True, index=True)
    environment = Column(String(100), nullable=True, index=True)

    # Discovery information
    discovery_source = Column(String(50), nullable=False, index=True)
    external_id = Column(String(500), nullable=True, index=True)

    # JSON fields for complex data
    labels = Column(JSON, nullable=False, default=dict)
    annotations = Column(JSON, nullable=False, default=dict)
    metadata = Column(JSON, nullable=False, default=dict)
    resource_usage = Column(JSON, nullable=False, default=dict)
    configuration = Column(JSON, nullable=False, default=dict)
    health_checks = Column(JSON, nullable=False, default=list)

    # Timestamps
    last_seen = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships for dependencies
    dependencies = relationship(
        "InfrastructureComponent",
        secondary=component_dependencies,
        primaryjoin=id == component_dependencies.c.component_id,
        secondaryjoin=id == component_dependencies.c.depends_on_id,
        back_populates="dependents"
    )

    dependents = relationship(
        "InfrastructureComponent",
        secondary=component_dependencies,
        primaryjoin=id == component_dependencies.c.depends_on_id,
        secondaryjoin=id == component_dependencies.c.component_id,
        back_populates="dependencies"
    )

    def to_model(self) -> InfrastructureComponentModel:
        """Convert SQLAlchemy model to Pydantic model"""
        return InfrastructureComponentModel(
            id=self.id,
            name=self.name,
            component_type=ComponentType(self.component_type),
            status=ComponentStatus(self.status),
            namespace=self.namespace,
            cluster=self.cluster,
            environment=self.environment,
            discovery_source=DiscoverySource(self.discovery_source),
            external_id=self.external_id,
            labels=self.labels or {},
            annotations=self.annotations or {},
            metadata=self.metadata or {},
            resource_usage=self.resource_usage or {},
            configuration=self.configuration or {},
            depends_on=[dep.id for dep in self.dependencies],
            dependents=[dep.id for dep in self.dependents],
            health_checks=self.health_checks or [],
            last_seen=self.last_seen,
            created_at=self.created_at,
            updated_at=self.updated_at
        )

    @classmethod
    def from_model(cls, component_model: InfrastructureComponentModel) -> "InfrastructureComponent":
        """Create SQLAlchemy model from Pydantic model"""
        return cls(
            id=component_model.id,
            name=component_model.name,
            component_type=component_model.component_type.value,
            status=component_model.status.value,
            namespace=component_model.namespace,
            cluster=component_model.cluster,
            environment=component_model.environment,
            discovery_source=component_model.discovery_source.value,
            external_id=component_model.external_id,
            labels=component_model.labels,
            annotations=component_model.annotations,
            metadata=component_model.metadata,
            resource_usage=component_model.resource_usage,
            configuration=component_model.configuration,
            health_checks=component_model.health_checks,
            last_seen=component_model.last_seen,
            created_at=component_model.created_at,
            updated_at=component_model.updated_at
        )