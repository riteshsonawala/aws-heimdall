# AWS Heimdall

A centralized AWS Account Management Service for managing hundreds of AWS accounts across multiple tenant teams.

## Overview

AWS Heimdall is a REST API service that provides:
- **Account Registry**: Centralized metadata storage for AWS accounts
- **Cross-Account Operations**: Execute administrative actions across accounts using role assumption
- **AWS Organizations Integration**: Sync and manage accounts from AWS Organizations
- **Audit Logging**: Complete audit trail of all operations
- **Extensible Actions Framework**: Pluggable system for adding new AWS operations

## Features

### Phase 1 (Current)

- ✅ Account Registry with full CRUD operations
- ✅ PostgreSQL database with Alembic migrations
- ✅ API key-based authentication
- ✅ Comprehensive audit logging
- ✅ Cross-account role assumption framework
- ✅ AWS Organizations integration
- ✅ Pluggable actions framework
- ✅ Initial AWS actions:
  - List resources (EC2, S3, RDS)
  - Apply tags to accounts
  - Get cost and usage data
- ✅ Docker setup for local development

## Architecture

```
aws-heimdall/
├── app/
│   ├── api/              # API route handlers
│   │   ├── accounts.py   # Account management endpoints
│   │   ├── actions.py    # AWS actions endpoints
│   │   └── health.py     # Health check endpoints
│   ├── actions/          # Pluggable AWS actions
│   │   ├── base.py       # Base action class and registry
│   │   ├── list_resources.py
│   │   ├── apply_tags.py
│   │   └── get_cost_data.py
│   ├── core/             # Core components
│   │   ├── config.py     # Configuration management
│   │   └── logging.py    # Structured logging
│   ├── db/               # Database components
│   │   ├── base.py       # SQLAlchemy base
│   │   └── session.py    # Database session management
│   ├── middleware/       # API middleware
│   │   └── auth.py       # API key authentication
│   ├── models/           # Database models
│   │   ├── account.py
│   │   └── audit_log.py
│   ├── schemas/          # Pydantic schemas
│   │   ├── account.py
│   │   ├── audit_log.py
│   │   └── aws_action.py
│   ├── services/         # Business logic services
│   │   ├── audit.py      # Audit logging service
│   │   ├── aws_client.py # AWS client management
│   │   └── aws_organizations.py
│   └── main.py           # FastAPI application
├── alembic/              # Database migrations
├── tests/                # Test suite
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Prerequisites

- Docker and Docker Compose
- AWS credentials configured (for AWS operations)
- Python 3.11+ (for local development without Docker)

## Quick Start

### 1. Clone and Setup

```bash
cd ~/Projects/aws-heimdall
cp .env.example .env
```

### 2. Configure Environment

Edit `.env` file:

```env
# Database
DATABASE_URL=postgresql+asyncpg://heimdall:heimdall_dev_password@db:5432/heimdall

# Authentication
API_KEYS=your-dev-key,another-key

# AWS Configuration
AWS_ORGANIZATIONS_ENABLED=true
AWS_ASSUME_ROLE_NAME=HeimdallCrossAccountRole
```

### 3. Start Services

```bash
docker-compose up -d
```

This will:
- Start PostgreSQL database
- Run Alembic migrations
- Start the FastAPI application on port 8000

### 4. Verify Installation

```bash
# Check health
curl http://localhost:8000/health

# Check readiness (includes DB and AWS checks)
curl http://localhost:8000/api/v1/health/ready
```

## API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Authentication

All API endpoints (except `/health`) require an API key via the `X-API-Key` header:

```bash
curl -H "X-API-Key: your-dev-key" http://localhost:8000/api/v1/accounts/
```

## Usage Examples

### Account Management

#### Create an Account

```bash
curl -X POST http://localhost:8000/api/v1/accounts/ \
  -H "X-API-Key: your-dev-key" \
  -H "Content-Type: application/json" \
  -d '{
    "aws_account_id": "123456789012",
    "account_name": "production-quant-team-a",
    "owner_team": "quant-team-a",
    "environment": "prod",
    "cost_center": "CC-1234",
    "status": "active",
    "tags": {
      "team": "quant-a",
      "purpose": "production"
    },
    "metadata": {
      "contact_email": "team-a@example.com"
    }
  }'
```

#### List Accounts

```bash
# List all accounts
curl -H "X-API-Key: your-dev-key" \
  http://localhost:8000/api/v1/accounts/

# Filter by team and environment
curl -H "X-API-Key: your-dev-key" \
  "http://localhost:8000/api/v1/accounts/?owner_team=quant-team-a&environment=prod"
```

#### Get Account by ID

```bash
curl -H "X-API-Key: your-dev-key" \
  http://localhost:8000/api/v1/accounts/1
```

#### Get Account by AWS Account ID

```bash
curl -H "X-API-Key: your-dev-key" \
  http://localhost:8000/api/v1/accounts/by-aws-id/123456789012
```

#### Update Account

```bash
curl -X PUT http://localhost:8000/api/v1/accounts/1 \
  -H "X-API-Key: your-dev-key" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "suspended",
    "metadata": {
      "reason": "billing issue"
    }
  }'
```

#### Delete Account

```bash
curl -X DELETE http://localhost:8000/api/v1/accounts/1 \
  -H "X-API-Key: your-dev-key"
```

### AWS Actions

#### List Available Actions

```bash
curl -H "X-API-Key: your-dev-key" \
  http://localhost:8000/api/v1/actions/
```

#### List Resources in an Account

```bash
curl -X POST http://localhost:8000/api/v1/actions/123456789012/execute \
  -H "X-API-Key: your-dev-key" \
  -H "Content-Type: application/json" \
  -d '{
    "action_type": "list_resources",
    "parameters": {}
  }'
```

#### Apply Tags to an Account

```bash
curl -X POST http://localhost:8000/api/v1/actions/123456789012/execute \
  -H "X-API-Key: your-dev-key" \
  -H "Content-Type: application/json" \
  -d '{
    "action_type": "apply_tags",
    "parameters": {
      "tags": {
        "Environment": "Production",
        "Team": "QuantA",
        "CostCenter": "CC-1234"
      }
    }
  }'
```

#### Get Cost Data

```bash
curl -X POST http://localhost:8000/api/v1/actions/123456789012/execute \
  -H "X-API-Key: your-dev-key" \
  -H "Content-Type: application/json" \
  -d '{
    "action_type": "get_cost_data",
    "parameters": {
      "start_date": "2024-10-01",
      "end_date": "2024-10-31",
      "granularity": "MONTHLY"
    }
  }'
```

## AWS Setup

### Cross-Account Role Configuration

For Heimdall to perform actions in target accounts, you need to set up cross-account roles:

1. **In each target account**, create an IAM role named `HeimdallCrossAccountRole` (or your configured name):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::MANAGEMENT_ACCOUNT_ID:root"
      },
      "Action": "sts:AssumeRole",
      "Condition": {
        "StringEquals": {
          "sts:ExternalId": "heimdall-cross-account"
        }
      }
    }
  ]
}
```

2. **Attach policies** for required permissions:
   - `ReadOnlyAccess` (for list resources action)
   - `ResourceGroupsandTagEditorFullAccess` (for tagging)
   - `AWSSupportAccess` (for cost data)

### AWS Organizations

If using AWS Organizations integration:

1. Run Heimdall from your **management account** or configure cross-account access
2. Ensure the role has `organizations:Describe*` and `organizations:List*` permissions

## Development

### Local Development (without Docker)

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL="postgresql+asyncpg://heimdall:password@localhost:5432/heimdall"
export API_KEYS="dev-key"

# Run migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --port 8000
```

### Running Tests

```bash
pytest tests/ -v --cov=app
```

### Database Migrations

```bash
# Create a new migration
alembic revision --autogenerate -m "description of changes"

# Apply migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1
```

## Adding New Actions

Create a new action by extending `BaseAction`:

```python
# app/actions/my_action.py
from typing import Dict, Any
from app.actions.base import BaseAction

class MyCustomAction(BaseAction):
    action_type = "my_custom_action"
    description = "Description of what this action does"

    def validate_parameters(self) -> None:
        # Validate required parameters
        if "required_param" not in self.parameters:
            raise ValueError("Missing required_param")

    async def execute(self) -> Dict[str, Any]:
        # Implement action logic
        from app.services.aws_client import aws_client_service

        client = aws_client_service.get_cross_account_client(
            "service_name",
            self.aws_account_id
        )

        # Perform AWS operations
        result = client.some_operation()

        return {
            "status": "success",
            "data": result
        }
```

Then register it in `app/actions/__init__.py`:

```python
from app.actions.my_action import MyCustomAction

action_registry.register(MyCustomAction)
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ENVIRONMENT` | Environment name | `development` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `DATABASE_URL` | PostgreSQL connection URL | Required |
| `API_KEYS` | Comma-separated API keys | `dev-key-1,dev-key-2` |
| `AWS_ORGANIZATIONS_ENABLED` | Enable Organizations integration | `true` |
| `AWS_ASSUME_ROLE_NAME` | IAM role name for cross-account access | `HeimdallCrossAccountRole` |
| `AWS_SESSION_DURATION` | Session duration in seconds | `3600` |
| `AWS_DEFAULT_REGION` | Default AWS region | `us-east-1` |

## Monitoring and Logging

### Structured Logging

All logs are emitted in structured format (JSON in production, pretty-printed in development):

```json
{
  "event": "account_created",
  "environment": "production",
  "service": "aws-heimdall",
  "timestamp": "2024-10-18T10:30:00Z",
  "account_id": 123,
  "aws_account_id": "123456789012"
}
```

### Audit Logs

All operations are logged to the `audit_logs` table:
- Account CRUD operations
- AWS action executions
- API authentication attempts

Query audit logs via database:

```sql
SELECT * FROM audit_logs
WHERE aws_account_id = '123456789012'
ORDER BY timestamp DESC
LIMIT 10;
```

## Production Deployment

### Security Checklist

- [ ] Change default API keys
- [ ] Use strong database passwords
- [ ] Enable HTTPS/TLS
- [ ] Restrict CORS origins
- [ ] Use AWS IAM roles instead of access keys
- [ ] Enable AWS CloudTrail for audit
- [ ] Set up monitoring and alerting
- [ ] Regular security updates

### Recommended Setup

1. **Database**: Use managed PostgreSQL (AWS RDS, etc.)
2. **Application**: Deploy on ECS/EKS or EC2 with Auto Scaling
3. **Credentials**: Use IAM roles for EC2/ECS tasks
4. **Networking**: Deploy in private subnets with ALB
5. **Monitoring**: CloudWatch, Datadog, or similar

## Troubleshooting

### Database Connection Issues

```bash
# Check if database is running
docker-compose ps

# View database logs
docker-compose logs db

# Connect to database
docker-compose exec db psql -U heimdall -d heimdall
```

### AWS Credential Issues

```bash
# Test AWS credentials
aws sts get-caller-identity

# Check health endpoint
curl http://localhost:8000/api/v1/health/ready
```

### View Application Logs

```bash
docker-compose logs -f api
```

## Future Enhancements (Phase 2+)

- [ ] Workflow orchestration (Temporal, Airflow)
- [ ] Web UI for account management
- [ ] Self-service account provisioning
- [ ] Cost anomaly detection
- [ ] Resource compliance checking
- [ ] Slack/Teams notifications
- [ ] RBAC with team-based access control
- [ ] GraphQL API
- [ ] Account lifecycle automation

## Contributing

1. Create a feature branch
2. Make your changes
3. Add tests
4. Submit a pull request

## License

Proprietary - Internal use only

## Support

For issues or questions, contact the platform team.