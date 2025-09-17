from datetime import datetime
from enum import Enum
from typing import Dict, Any, Optional, List, Union
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator
from sqlalchemy import Column, String, DateTime, JSON, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class ConfigCategory(str, Enum):
    ANALYSIS = "analysis"
    NOTIFICATIONS = "notifications"
    INTEGRATIONS = "integrations"
    SECURITY = "security"
    MONITORING = "monitoring"
    PERFORMANCE = "performance"


class ConfigScope(str, Enum):
    GLOBAL = "global"
    ENVIRONMENT = "environment"
    USER = "user"
    SESSION = "session"


class AnalysisConfig(BaseModel):
    """Configuration for analysis engine"""

    timeout_seconds: int = Field(default=300, ge=30, le=3600)
    max_alerts_per_session: int = Field(default=1000, ge=1, le=10000)
    correlation_window_minutes: int = Field(default=60, ge=1, le=1440)

    ai_model_settings: Dict[str, Any] = Field(default_factory=lambda: {
        "model": "gpt-4",
        "temperature": 0.1,
        "max_tokens": 2000,
        "timeout_seconds": 120
    })

    storm_detection: Dict[str, Any] = Field(default_factory=lambda: {
        "enabled": True,
        "threshold_alerts_per_minute": 50,
        "threshold_window_minutes": 5,
        "suppression_duration_minutes": 30
    })

    infrastructure_discovery: Dict[str, Any] = Field(default_factory=lambda: {
        "enabled": True,
        "cache_duration_minutes": 60,
        "max_components": 1000,
        "discovery_sources": ["kubernetes", "docker", "aws"]
    })


class NotificationsConfig(BaseModel):
    """Configuration for notification delivery"""

    slack: Dict[str, Any] = Field(default_factory=lambda: {
        "enabled": True,
        "default_channel": "#alerts",
        "rate_limit_per_hour": 50,
        "thread_replies": True,
        "mention_on_critical": True
    })

    email: Dict[str, Any] = Field(default_factory=lambda: {
        "enabled": True,
        "smtp_host": "localhost",
        "smtp_port": 587,
        "use_tls": True,
        "rate_limit_per_hour": 20,
        "default_recipients": []
    })

    webhook: Dict[str, Any] = Field(default_factory=lambda: {
        "enabled": False,
        "default_url": None,
        "timeout_seconds": 30,
        "retry_attempts": 3,
        "retry_delay_seconds": 60
    })


class IntegrationsConfig(BaseModel):
    """Configuration for external integrations"""

    kubernetes: Dict[str, Any] = Field(default_factory=lambda: {
        "enabled": True,
        "config_path": None,  # Use in-cluster config if None
        "namespaces": [],  # Empty means all namespaces
        "rate_limit_requests_per_second": 10
    })

    docker: Dict[str, Any] = Field(default_factory=lambda: {
        "enabled": True,
        "socket_path": "/var/run/docker.sock",
        "api_version": "auto"
    })

    aws: Dict[str, Any] = Field(default_factory=lambda: {
        "enabled": True,
        "regions": ["us-east-1", "us-west-2"],
        "services": ["ec2", "ecs", "eks", "rds"],
        "use_instance_metadata": True
    })

    prometheus: Dict[str, Any] = Field(default_factory=lambda: {
        "enabled": True,
        "url": "http://prometheus:9090",
        "timeout_seconds": 30,
        "query_timeout_seconds": 60
    })


class SecurityConfig(BaseModel):
    """Configuration for security and authentication"""

    authentication: Dict[str, Any] = Field(default_factory=lambda: {
        "enabled": True,
        "token_expiry_hours": 24,
        "require_https": True,
        "allowed_origins": ["*"]
    })

    vault: Dict[str, Any] = Field(default_factory=lambda: {
        "enabled": True,
        "url": "http://vault:8200",
        "auth_method": "kubernetes",
        "secret_path": "secret/infra-analysis",
        "lease_duration_hours": 1
    })

    encryption: Dict[str, Any] = Field(default_factory=lambda: {
        "encrypt_at_rest": True,
        "encrypt_in_transit": True,
        "key_rotation_days": 90
    })


class MonitoringConfig(BaseModel):
    """Configuration for monitoring and observability"""

    metrics: Dict[str, Any] = Field(default_factory=lambda: {
        "enabled": True,
        "prometheus_port": 9090,
        "collection_interval_seconds": 15,
        "retention_days": 30
    })

    logging: Dict[str, Any] = Field(default_factory=lambda: {
        "level": "INFO",
        "format": "json",
        "include_request_id": True,
        "log_sensitive_data": False,
        "retention_days": 30
    })

    tracing: Dict[str, Any] = Field(default_factory=lambda: {
        "enabled": False,
        "jaeger_endpoint": None,
        "sample_rate": 0.1
    })


class PerformanceConfig(BaseModel):
    """Configuration for performance optimization"""

    caching: Dict[str, Any] = Field(default_factory=lambda: {
        "enabled": True,
        "redis_url": "redis://redis:6379",
        "default_ttl_seconds": 3600,
        "max_memory_mb": 512
    })

    database: Dict[str, Any] = Field(default_factory=lambda: {
        "pool_size": 10,
        "max_overflow": 20,
        "pool_timeout_seconds": 30,
        "query_timeout_seconds": 30
    })

    async_processing: Dict[str, Any] = Field(default_factory=lambda: {
        "max_concurrent_analyses": 5,
        "worker_pool_size": 10,
        "queue_max_size": 1000
    })


class ConfigurationModel(BaseModel):
    """Pydantic model for configuration validation and serialization"""

    id: UUID = Field(default_factory=uuid4)
    category: ConfigCategory
    scope: ConfigScope = ConfigScope.GLOBAL
    environment: Optional[str] = None
    user_id: Optional[str] = None

    # Configuration data based on category
    analysis: Optional[AnalysisConfig] = None
    notifications: Optional[NotificationsConfig] = None
    integrations: Optional[IntegrationsConfig] = None
    security: Optional[SecurityConfig] = None
    monitoring: Optional[MonitoringConfig] = None
    performance: Optional[PerformanceConfig] = None

    # Metadata
    description: Optional[str] = None
    version: str = Field(default="1.0")
    is_active: bool = Field(default=True)

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: Optional[str] = None
    updated_by: Optional[str] = None

    @validator('analysis', 'notifications', 'integrations', 'security', 'monitoring', 'performance')
    def validate_category_config(cls, v, values, field):
        category = values.get('category')
        if category and v:
            expected_field = category.value
            if field.name != expected_field:
                raise ValueError(f"Configuration category {category} should only have {expected_field} config")
        return v

    @validator('environment')
    def validate_environment_scope(cls, v, values):
        scope = values.get('scope')
        if scope == ConfigScope.ENVIRONMENT and not v:
            raise ValueError("Environment scope requires environment name")
        elif scope != ConfigScope.ENVIRONMENT and v:
            raise ValueError("Environment name only allowed for environment scope")
        return v

    @validator('user_id')
    def validate_user_scope(cls, v, values):
        scope = values.get('scope')
        if scope == ConfigScope.USER and not v:
            raise ValueError("User scope requires user ID")
        elif scope != ConfigScope.USER and v:
            raise ValueError("User ID only allowed for user scope")
        return v

    def get_config_by_category(self) -> Optional[BaseModel]:
        """Get the configuration object for this category"""
        category_map = {
            ConfigCategory.ANALYSIS: self.analysis,
            ConfigCategory.NOTIFICATIONS: self.notifications,
            ConfigCategory.INTEGRATIONS: self.integrations,
            ConfigCategory.SECURITY: self.security,
            ConfigCategory.MONITORING: self.monitoring,
            ConfigCategory.PERFORMANCE: self.performance
        }
        return category_map.get(self.category)

    def to_dict(self, exclude_sensitive: bool = True) -> Dict[str, Any]:
        """Convert to dictionary, optionally excluding sensitive values"""
        data = self.dict(exclude_unset=True, exclude_none=True)

        if exclude_sensitive:
            # Remove sensitive configuration values
            sensitive_patterns = ['password', 'secret', 'key', 'token', 'credential']
            data = self._remove_sensitive_values(data, sensitive_patterns)

        return data

    def _remove_sensitive_values(self, data: Any, patterns: List[str]) -> Any:
        """Recursively remove sensitive values from configuration"""
        if isinstance(data, dict):
            result = {}
            for key, value in data.items():
                if any(pattern in key.lower() for pattern in patterns):
                    result[key] = "***HIDDEN***"
                else:
                    result[key] = self._remove_sensitive_values(value, patterns)
            return result
        elif isinstance(data, list):
            return [self._remove_sensitive_values(item, patterns) for item in data]
        else:
            return data

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }


class Configuration(Base):
    """SQLAlchemy model for configuration persistence"""

    __tablename__ = "configurations"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    category = Column(String(50), nullable=False, index=True)
    scope = Column(String(20), nullable=False, index=True, default=ConfigScope.GLOBAL.value)
    environment = Column(String(100), nullable=True, index=True)
    user_id = Column(String(255), nullable=True, index=True)

    # Configuration data stored as JSON
    config_data = Column(JSON, nullable=False, default=dict)

    # Metadata
    description = Column(Text, nullable=True)
    version = Column(String(50), nullable=False, default="1.0")
    is_active = Column(Boolean, nullable=False, default=True, index=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    created_by = Column(String(255), nullable=True)
    updated_by = Column(String(255), nullable=True)

    def to_model(self) -> ConfigurationModel:
        """Convert SQLAlchemy model to Pydantic model"""
        category = ConfigCategory(self.category)
        config_data = self.config_data or {}

        # Create the appropriate config object based on category
        category_config = None
        if category == ConfigCategory.ANALYSIS and config_data:
            category_config = AnalysisConfig.parse_obj(config_data)
        elif category == ConfigCategory.NOTIFICATIONS and config_data:
            category_config = NotificationsConfig.parse_obj(config_data)
        elif category == ConfigCategory.INTEGRATIONS and config_data:
            category_config = IntegrationsConfig.parse_obj(config_data)
        elif category == ConfigCategory.SECURITY and config_data:
            category_config = SecurityConfig.parse_obj(config_data)
        elif category == ConfigCategory.MONITORING and config_data:
            category_config = MonitoringConfig.parse_obj(config_data)
        elif category == ConfigCategory.PERFORMANCE and config_data:
            category_config = PerformanceConfig.parse_obj(config_data)

        # Build kwargs for ConfigurationModel
        kwargs = {
            "id": self.id,
            "category": category,
            "scope": ConfigScope(self.scope),
            "environment": self.environment,
            "user_id": self.user_id,
            "description": self.description,
            "version": self.version,
            "is_active": self.is_active,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "created_by": self.created_by,
            "updated_by": self.updated_by
        }

        # Add the category-specific config
        if category_config:
            kwargs[category.value] = category_config

        return ConfigurationModel(**kwargs)

    @classmethod
    def from_model(cls, config_model: ConfigurationModel) -> "Configuration":
        """Create SQLAlchemy model from Pydantic model"""
        # Get the configuration data for the specific category
        config_data = {}
        category_config = config_model.get_config_by_category()
        if category_config:
            config_data = category_config.dict()

        return cls(
            id=config_model.id,
            category=config_model.category.value,
            scope=config_model.scope.value,
            environment=config_model.environment,
            user_id=config_model.user_id,
            config_data=config_data,
            description=config_model.description,
            version=config_model.version,
            is_active=config_model.is_active,
            created_at=config_model.created_at,
            updated_at=config_model.updated_at,
            created_by=config_model.created_by,
            updated_by=config_model.updated_by
        )