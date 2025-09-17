# Quickstart Guide: Prometheus Alert Analysis AI Agent

## Overview

This guide walks through setting up and validating the Prometheus Alert Analysis AI Agent. The system automatically monitors Prometheus alerts, performs comprehensive root cause analysis, and delivers actionable reports to Slack and email channels.

## Prerequisites

- Kubernetes cluster with Prometheus and AlertManager installed
- HashiCorp Vault for secret management
- Slack workspace with bot permissions
- SMTP server for email delivery
- Python 3.11+ development environment

## Quick Setup

### 1. Environment Configuration

```bash
# Clone the repository
git clone https://github.com/company/infra-analysis-agent.git
cd infra-analysis-agent

# Create environment configuration
cp .env.example .env
```

Edit `.env` with your environment-specific values:

```bash
# Database Configuration
DATABASE_URL=postgresql://user:password@localhost:5432/alert_analysis
REDIS_URL=redis://localhost:6379/0

# Vault Configuration
VAULT_ADDR=https://vault.company.com
VAULT_ROLE=infra-analysis-agent
VAULT_NAMESPACE=default

# AI Configuration
OPENAI_API_KEY_VAULT_PATH=secret/ai/openai
LANGCHAIN_API_KEY_VAULT_PATH=secret/ai/langchain

# Notification Configuration
SLACK_BOT_TOKEN_VAULT_PATH=secret/notifications/slack
SMTP_CONFIG_VAULT_PATH=secret/notifications/smtp

# Alert Processing
PROMETHEUS_WEBHOOK_TOKEN_VAULT_PATH=secret/prometheus/webhook
ALERT_CORRELATION_WINDOW=300  # 5 minutes
MAX_ANALYSIS_DURATION=300     # 5 minutes

# Performance Tuning
MAX_CONCURRENT_ANALYSIS=5
BATCH_SIZE=50
WORKER_PROCESSES=4
```

### 2. Dependencies Installation

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install development dependencies (optional)
pip install -r requirements-dev.txt

# Set up pre-commit hooks
pre-commit install
```

### 3. Database Setup

```bash
# Initialize database schema
python -m src.cli.db init

# Run migrations
python -m src.cli.db migrate

# Verify database connection
python -m src.cli.db health-check
```

### 4. Vault Configuration

```bash
# Configure Vault authentication
python -m src.cli.vault setup

# Store required secrets (replace with actual values)
python -m src.cli.vault set secret/ai/openai api_key=your-openai-key
python -m src.cli.vault set secret/notifications/slack bot_token=xoxb-your-slack-token
python -m src.cli.vault set secret/prometheus/webhook token=your-webhook-secret
```

### 5. Start the Service

```bash
# Start in development mode
python -m src.main --dev

# Or using Docker
docker-compose up -d

# Or in production with Kubernetes
kubectl apply -f k8s/
```

## Configuration Validation

### 1. Health Check

```bash
# Check system health
curl https://alert-analyzer.company.com/api/v1/health

# Expected response:
{
  "status": "healthy",
  "timestamp": "2025-09-17T10:30:00Z",
  "version": "1.0.0",
  "dependencies": {
    "database": {"status": "healthy", "lastChecked": "2025-09-17T10:30:00Z"},
    "redis": {"status": "healthy", "lastChecked": "2025-09-17T10:30:00Z"},
    "vault": {"status": "healthy", "lastChecked": "2025-09-17T10:30:00Z"},
    "prometheus": {"status": "healthy", "lastChecked": "2025-09-17T10:30:00Z"}
  }
}
```

### 2. Configuration Test

```bash
# Test configuration access
python -m src.cli.config test

# View current configuration
python -m src.cli.config list

# Update alert thresholds
python -m src.cli.config set alert_thresholds.critical_severity_threshold critical
```

### 3. Authentication Test

```bash
# Test Vault authentication
python -m src.cli.vault test-auth

# Test cloud provider authentication
python -m src.cli.auth test-aws
python -m src.cli.auth test-gcp
python -m src.cli.auth test-kubernetes
```

## Prometheus AlertManager Integration

### 1. Configure Webhook

Add to your AlertManager configuration (`alertmanager.yml`):

```yaml
global:
  resolve_timeout: 5m

route:
  group_by: ['alertname', 'cluster', 'service']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 1h
  receiver: 'ai-analysis-webhook'

receivers:
- name: 'ai-analysis-webhook'
  webhook_configs:
  - url: 'https://alert-analyzer.company.com/api/v1/alerts/webhook'
    send_resolved: true
    max_alerts: 100
    http_config:
      bearer_token_file: '/etc/alertmanager/secrets/webhook-token'
```

### 2. Test Webhook Integration

```bash
# Send a test alert
curl -X POST https://alert-analyzer.company.com/api/v1/alerts/webhook \
  -H "Authorization: Bearer your-webhook-token" \
  -H "Content-Type: application/json" \
  -d '{
    "receiver": "ai-analysis-webhook",
    "status": "firing",
    "alerts": [{
      "status": "firing",
      "labels": {
        "alertname": "HighCPUUsage",
        "instance": "web-01:9100",
        "severity": "warning",
        "service": "web-frontend"
      },
      "annotations": {
        "description": "CPU usage is above 80%",
        "summary": "High CPU usage detected"
      },
      "startsAt": "2025-09-17T10:30:00.000Z",
      "fingerprint": "test123"
    }],
    "groupKey": "test-group",
    "version": "4"
  }'

# Expected response:
{
  "message": "Alerts received and processed successfully",
  "alertsReceived": 1,
  "sessionsTriggered": ["550e8400-e29b-41d4-a716-446655440000"],
  "correlatedAlerts": 0,
  "suppressedAlerts": 0
}
```

## End-to-End Testing

### 1. Trigger Test Analysis

```bash
# Start a test analysis session
SESSION_ID=$(python -m src.cli.test trigger-analysis \
  --alert-name "TestHighCPU" \
  --severity "warning" \
  --service "test-service" \
  --instance "test-01:9100")

echo "Analysis session started: $SESSION_ID"
```

### 2. Monitor Analysis Progress

```bash
# Check analysis status
python -m src.cli.analysis status $SESSION_ID

# Follow analysis logs
python -m src.cli.analysis logs $SESSION_ID --follow

# Expected progression:
# Status: pending -> in_progress -> completed
```

### 3. Verify Report Generation

```bash
# List reports for session
python -m src.cli.reports list $SESSION_ID

# Generate and deliver test report
python -m src.cli.reports deliver $SESSION_ID \
  --type summary \
  --format slack \
  --target "#alerts-test"

# Check delivery status
python -m src.cli.reports status $SESSION_ID
```

### 4. Test Infrastructure Discovery

```bash
# Test component discovery
python -m src.cli.discovery test-kubernetes
python -m src.cli.discovery test-docker
python -m src.cli.discovery test-aws

# View discovered components
python -m src.cli.discovery list --component-type pod
python -m src.cli.discovery list --component-type service
```

## Performance Validation

### 1. Load Testing

```bash
# Install load testing tools
pip install locust

# Run load test
locust -f tests/load/webhook_load_test.py \
  --host https://alert-analyzer.company.com \
  --users 50 \
  --spawn-rate 10 \
  --run-time 5m

# Expected metrics:
# - Alert processing: >1000 alerts/minute
# - Analysis latency: <5 seconds average
# - Report generation: <30 seconds
```

### 2. Memory and CPU Monitoring

```bash
# Monitor system resources
python -m src.cli.metrics system

# Check performance metrics
curl https://alert-analyzer.company.com/api/v1/metrics

# Key metrics to monitor:
# - alerts_processed_total
# - analysis_duration_seconds
# - memory_usage_bytes
# - cpu_usage_percent
```

## Troubleshooting

### Common Issues

**1. Webhook Authentication Errors**
```bash
# Verify webhook token
python -m src.cli.vault get secret/prometheus/webhook

# Test webhook endpoint
curl -I https://alert-analyzer.company.com/api/v1/alerts/webhook
```

**2. Database Connection Issues**
```bash
# Check database connectivity
python -m src.cli.db ping

# Verify database schema
python -m src.cli.db schema-check
```

**3. Analysis Timeout Errors**
```bash
# Check analysis queue depth
python -m src.cli.analysis queue-status

# Review timeout configuration
python -m src.cli.config get alert_processing.max_analysis_duration
```

**4. Notification Delivery Failures**
```bash
# Test Slack integration
python -m src.cli.notifications test-slack "#test-channel"

# Test email delivery
python -m src.cli.notifications test-email "test@company.com"

# Check delivery logs
python -m src.cli.logs notifications --level error
```

### Debug Mode

```bash
# Enable debug logging
export LOG_LEVEL=DEBUG

# Start with debug mode
python -m src.main --debug

# View detailed logs
tail -f logs/alert-analysis.log
```

### Support

For additional support:

1. **Documentation**: https://docs.company.com/infra-analysis-agent
2. **Issue Tracking**: https://github.com/company/infra-analysis-agent/issues
3. **Slack Channel**: #infra-analysis-support
4. **On-call**: page-infra-analysis-team

## Next Steps

After successful validation:

1. **Configure Production Alerts**: Set up your actual Prometheus alert rules
2. **Customize Analysis Rules**: Configure component dependencies and correlation rules
3. **Set Up Monitoring**: Deploy dashboards and alerting for the agent itself
4. **Training**: Schedule team training on using analysis reports
5. **Runbooks**: Create runbooks for common analysis scenarios

## Configuration Reference

### Alert Thresholds
```json
{
  "critical_severity_threshold": "critical",
  "analysis_trigger_threshold": "warning",
  "storm_detection_threshold": 50,
  "correlation_window_seconds": 300
}
```

### Notification Channels
```json
{
  "slack_channels": {
    "critical": "#incidents",
    "warning": "#alerts",
    "info": "#monitoring"
  },
  "email_lists": {
    "critical": ["oncall@company.com"],
    "warning": ["team@company.com"]
  }
}
```

### AI Parameters
```json
{
  "model_version": "gpt-4",
  "confidence_threshold": 0.7,
  "max_context_tokens": 8192,
  "analysis_timeout_seconds": 300
}
```