# Data Model: Prometheus Alert Analysis AI Agent

## Core Entities

### Alert
Represents a Prometheus alert with enriched metadata for analysis.

**Attributes:**
- `fingerprint`: string (primary key) - Unique identifier for deduplication
- `alert_name`: string - Name of the alert rule (e.g., "HighCPUUsage")
- `severity`: enum - [critical, warning, info] - Alert severity level
- `status`: enum - [firing, resolved, silenced] - Current alert state
- `labels`: map[string]string - Prometheus alert labels (service, instance, etc.)
- `annotations`: map[string]string - Human-readable descriptions and runbook links
- `started_at`: timestamp - When alert started firing
- `resolved_at`: timestamp? - When alert was resolved (null if still firing)
- `received_at`: timestamp - When agent received the alert
- `raw_payload`: json - Original AlertManager webhook payload

**Relationships:**
- One-to-many with AnalysisSession (one alert can trigger multiple analysis sessions)
- Many-to-many with InfrastructureComponent (alert affects multiple components)

**Validation Rules:**
- Fingerprint must be unique and non-empty
- Severity must be valid enum value
- Labels must contain at least 'alertname' key
- started_at must be <= received_at

### AnalysisSession
Represents a complete investigation cycle triggered by one or more correlated alerts.

**Attributes:**
- `session_id`: uuid (primary key) - Unique session identifier
- `trigger_alert_fingerprint`: string - Primary alert that triggered analysis
- `correlated_alert_fingerprints`: array[string] - Related alerts processed together
- `session_type`: enum - [immediate, batch, scheduled] - Analysis trigger type
- `status`: enum - [pending, in_progress, completed, failed, timeout] - Session state
- `started_at`: timestamp - Analysis start time
- `completed_at`: timestamp? - Analysis completion time
- `timeout_at`: timestamp - Maximum analysis duration (default: 5 minutes)
- `analysis_depth`: enum - [basic, comprehensive, deep] - Analysis complexity level
- `findings`: json - Structured analysis results
- `recommendations`: json - Solution recommendations with confidence scores
- `confidence_score`: float - Overall analysis confidence (0.0-1.0)
- `ai_model_version`: string - Version of AI model used for analysis

**Relationships:**
- Many-to-one with Alert (multiple alerts can be part of one session)
- One-to-many with Report (one session can generate multiple reports)
- Many-to-many with InfrastructureComponent (session analyzes multiple components)

**Validation Rules:**
- Session ID must be unique UUID
- Status transitions must follow valid state machine
- timeout_at must be >= started_at
- confidence_score must be between 0.0 and 1.0

**State Transitions:**
```
pending -> in_progress -> [completed | failed | timeout]
```

### InfrastructureComponent
Represents monitored elements across the DevOps stack.

**Attributes:**
- `component_id`: string (primary key) - Unique component identifier
- `component_type`: enum - [pod, service, node, deployment, database, load_balancer, git_repo, pipeline] - Component category
- `name`: string - Human-readable component name
- `namespace`: string? - Kubernetes namespace or logical grouping
- `cluster`: string? - Cluster or environment identifier
- `labels`: map[string]string - Component metadata and tags
- `discovery_source`: enum - [kubernetes, docker, aws, gcp, azure, git] - How component was discovered
- `last_seen`: timestamp - Last time component was observed
- `status`: enum - [healthy, degraded, unhealthy, unknown] - Current health status
- `dependencies`: array[string] - Component IDs this component depends on
- `dependents`: array[string] - Component IDs that depend on this component
- `metadata`: json - Additional component-specific information

**Relationships:**
- Many-to-many with Alert (component can have multiple alerts)
- Many-to-many with AnalysisSession (component can be analyzed in multiple sessions)
- Self-referential for dependencies/dependents

**Validation Rules:**
- Component ID must be unique and follow naming conventions
- Component type must be valid enum value
- Dependencies must reference existing component IDs
- last_seen must be valid timestamp

### Report
Contains structured analysis results and delivery metadata.

**Attributes:**
- `report_id`: uuid (primary key) - Unique report identifier
- `session_id`: uuid - Associated analysis session
- `report_type`: enum - [summary, detailed, executive] - Report format type
- `format`: enum - [json, markdown, html, slack, email] - Output format
- `title`: string - Report title
- `summary`: text - Executive summary of findings
- `root_cause_analysis`: json - Detailed root cause findings
- `solution_recommendations`: json - Prioritized solution recommendations
- `impact_assessment`: json - Analysis of affected systems and severity
- `timeline`: json - Chronological sequence of events
- `artifacts`: json - Supporting evidence (logs, metrics, config changes)
- `generated_at`: timestamp - Report generation time
- `delivered_at`: timestamp? - When report was delivered
- `delivery_status`: enum - [pending, delivered, failed, retrying] - Delivery state
- `delivery_targets`: array[string] - Slack channels, email addresses, etc.

**Relationships:**
- Many-to-one with AnalysisSession (multiple reports per session)
- One-to-many with DeliveryAttempt (multiple delivery attempts per report)

**Validation Rules:**
- Report ID must be unique UUID
- Session ID must reference existing AnalysisSession
- generated_at must be <= current time
- delivery_targets must be valid according to format

### Configuration
Stores system settings and operational parameters.

**Attributes:**
- `config_id`: string (primary key) - Configuration key identifier
- `category`: enum - [alert_thresholds, notification_channels, ai_parameters, authentication, discovery] - Config category
- `value`: json - Configuration value (type varies by key)
- `description`: text - Human-readable description
- `created_at`: timestamp - Configuration creation time
- `updated_at`: timestamp - Last modification time
- `updated_by`: string - User or system that made the change
- `is_sensitive`: boolean - Whether value contains secrets
- `environment`: string - Environment scope (production, staging, etc.)

**Relationships:**
- Standalone entity (no direct relationships)

**Validation Rules:**
- Config ID must be unique within environment
- Category must be valid enum value
- updated_at must be >= created_at
- Sensitive configurations must be encrypted

## Entity Relationships Diagram

```
Alert ----< AnalysisSession >---- Report
  |              |                   |
  |              |                   v
  |              |              DeliveryAttempt
  |              |
  v              v
InfrastructureComponent
  |
  v (self-reference)
InfrastructureComponent
```

## Data Storage Strategy

### Primary Storage (PostgreSQL)
- **Tables**: All entities with full ACID compliance
- **Indexes**: Optimized for time-based queries and fingerprint lookups
- **Retention**: 90-day rolling window for alerts, permanent for analysis results

### Cache Layer (Redis)
- **Active Alerts**: Current firing alerts for real-time correlation
- **Session State**: In-progress analysis sessions with TTL
- **Component Discovery**: Recent infrastructure snapshots (15-minute TTL)

### Time-Series Data
- **Metrics**: Prometheus for operational metrics and performance data
- **Logs**: Structured logging to support analysis result queries

## Data Lifecycle Management

### Alert Data
- **Retention**: 90 days for raw alerts, 1 year for analysis summaries
- **Archival**: Compress and move to object storage after retention period
- **Cleanup**: Automated job removes expired data weekly

### Analysis Sessions
- **Active Sessions**: Kept in Redis with 1-hour TTL
- **Completed Sessions**: Persisted to PostgreSQL permanently
- **Large Artifacts**: Store in object storage, reference in database

### Component Discovery
- **Real-time Cache**: 15-minute TTL in Redis for active components
- **Historical Snapshots**: Daily snapshots stored for trend analysis
- **Dependency Mapping**: Updated incrementally with change detection

## Performance Considerations

### Read Patterns
- **Alert Correlation**: Frequent lookups by fingerprint and time range
- **Component Discovery**: High-volume queries for dependency mapping
- **Report Generation**: Complex joins across multiple entities

### Write Patterns
- **Alert Ingestion**: High-frequency writes during incidents (1000+ alerts/hour)
- **Analysis Updates**: Frequent status updates during processing
- **Configuration Changes**: Low-frequency but critical consistency requirements

### Optimization Strategies
- **Partitioning**: Time-based partitioning for alerts and sessions
- **Indexing**: Composite indexes on frequently queried combinations
- **Caching**: Multi-layer caching with intelligent invalidation
- **Connection Pooling**: Optimized database connection management