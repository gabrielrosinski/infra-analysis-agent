# Claude Code Agent Context: Infrastructure Analysis Agent

## Project Overview

AI-powered agent for automated Prometheus alert analysis that performs comprehensive root cause analysis across DevOps infrastructure and delivers actionable reports to Slack and email channels.

## Architecture

- **Type**: Single backend service with AI analysis capabilities
- **Language**: Python 3.11
- **Framework**: FastAPI for REST API, LangChain for AI orchestration
- **Storage**: PostgreSQL (analysis history), Redis (real-time correlation)
- **Deployment**: Kubernetes with horizontal scaling

## Key Components

### Alert Processing Pipeline
- Prometheus AlertManager webhook integration
- Real-time alert correlation with sliding windows
- Storm detection and intelligent suppression
- Multi-tier analysis (immediate -> comprehensive -> deep)

### AI Analysis Engine
- Hybrid approach: LangChain for complex reasoning + scikit-learn for real-time classification
- Infrastructure component discovery across Kubernetes, Docker, cloud providers
- Dependency graph analysis for cascading failure detection
- Natural language report generation with confidence scoring

### Security & Authentication
- HashiCorp Vault for secret management
- Workload identity federation (AWS IRSA, GCP Workload Identity)
- mTLS for service-to-service communication
- Comprehensive audit logging

## Current Development Status

**Phase**: Implementation planning completed
- ✅ Feature specification with 13 functional requirements
- ✅ Technical research covering AI frameworks, Prometheus integration, infrastructure discovery
- ✅ Data model with 5 core entities and relationships
- ✅ OpenAPI contracts for REST endpoints
- ✅ Quickstart guide with validation procedures

**Next Phase**: Task generation for implementation
- Pending: Contract tests, model implementation, AI service integration

## Technology Stack

### Core Dependencies
```python
# Web Framework & API
fastapi>=0.104.0
uvicorn>=0.24.0
pydantic>=2.4.0

# AI & Analysis
langchain>=0.1.0
openai>=1.0.0
scikit-learn>=1.3.0
pandas>=2.1.0

# Infrastructure APIs
kubernetes>=28.1.0
docker>=6.1.0
boto3>=1.34.0
google-cloud>=0.34.0
azure-mgmt>=4.0.0

# Data Storage
asyncpg>=0.29.0
redis>=5.0.0
sqlalchemy>=2.0.0

# Security & Auth
hvac>=1.2.0  # HashiCorp Vault
cryptography>=41.0.0
pyjwt>=2.8.0
```

### Key Patterns
- **Async Processing**: Heavy use of asyncio for concurrent alert processing
- **Circuit Breakers**: Fault tolerance for external API calls
- **Caching Strategy**: Multi-layer with Redis + in-memory for performance
- **Event-Driven**: Webhook-based architecture for real-time processing

## Development Guidelines

### Code Organization
```
src/
├── models/          # Data models and database schemas
├── services/        # Business logic and AI analysis
├── api/            # FastAPI routes and request handling
├── integrations/   # External system integrations
├── cli/            # Command-line management tools
└── lib/            # Shared utilities and helpers
```

### Testing Strategy
- **Contract Tests**: API endpoint validation against OpenAPI spec
- **Integration Tests**: End-to-end alert processing workflows
- **Unit Tests**: Individual component logic with mocking
- **Load Tests**: Performance validation with Locust

### Configuration Management
- Environment-specific configs via Vault
- Feature flags for gradual rollout
- Dynamic configuration reload without restarts
- Secrets rotation with zero downtime

## Recent Architectural Decisions

1. **AI Framework Choice**: Hybrid LangChain + traditional ML for cost/performance balance
2. **Storage Strategy**: PostgreSQL primary + Redis cache for real-time operations
3. **Authentication Pattern**: Workload identity federation over static credentials
4. **Alert Correlation**: Time-based sliding windows with dependency graph analysis
5. **Deployment Model**: Kubernetes-native with service mesh integration

## Performance Requirements

- **Alert Processing**: <100ms initial triage, <5s comprehensive analysis
- **Throughput**: 1000+ alerts/hour during incidents
- **Availability**: 99.5% uptime with graceful degradation
- **Resource Limits**: <1GB memory per analysis, auto-scaling based on queue depth

## Integration Points

### Incoming
- **Prometheus AlertManager**: Webhook payload processing
- **Infrastructure APIs**: Discovery and monitoring data collection
- **Configuration Management**: Dynamic settings from Vault

### Outgoing
- **Slack API**: Real-time report delivery to channels
- **SMTP**: Email report distribution
- **Metrics Export**: Prometheus metrics for observability
- **Audit Logs**: Structured logging to SIEM systems

## Operational Considerations

### Monitoring
- Custom Prometheus metrics for analysis pipeline
- Grafana dashboards for operational visibility
- Alert on system health and processing delays

### Troubleshooting
- Structured logging with correlation IDs
- Debug endpoints for manual analysis triggering
- CLI tools for configuration and health checks

### Security
- Regular vulnerability scanning
- Secrets rotation automation
- Network policy enforcement
- Compliance audit logging

---

*Last Updated: 2025-09-17 | Feature Branch: 001-i-want-to | Status: Design Complete*