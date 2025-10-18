# API Reference

Complete API reference for AWS Heimdall.

## Base URL

```
http://localhost:8000/api/v1
```

## Authentication

All endpoints (except `/health`) require an API key via the `X-API-Key` header:

```
X-API-Key: your-api-key
```

## Endpoints

### Health Checks

#### GET /health

Basic health check (no authentication required).

**Response:**
```json
{
  "status": "healthy",
  "service": "aws-heimdall",
  "version": "1.0.0",
  "environment": "development"
}
```

#### GET /api/v1/health/ready

Readiness check including database and AWS credentials.

**Response:**
```json
{
  "status": "ready",
  "service": "aws-heimdall",
  "version": "1.0.0",
  "environment": "development",
  "checks": {
    "database": "healthy",
    "aws_credentials": "healthy"
  },
  "aws_identity": {
    "account_id": "999999999999",
    "arn": "arn:aws:iam::999999999999:user/heimdall",
    "user_id": "AIDAXXXXXXXXXXXXXXXXX"
  }
}
```

---

### Account Management

#### POST /api/v1/accounts/

Create a new account.

**Request Body:**
```json
{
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
    "contact_email": "team-a@example.com",
    "slack_channel": "#team-a"
  },
  "assume_role_arn": "arn:aws:iam::123456789012:role/HeimdallCrossAccountRole"
}
```

**Response:** `201 Created`
```json
{
  "id": 1,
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
    "contact_email": "team-a@example.com",
    "slack_channel": "#team-a"
  },
  "assume_role_arn": "arn:aws:iam::123456789012:role/HeimdallCrossAccountRole",
  "created_at": "2024-10-18T10:30:00Z",
  "updated_at": "2024-10-18T10:30:00Z"
}
```

**Validation:**
- `aws_account_id`: 12-digit numeric string
- `environment`: One of `dev`, `staging`, `prod`, `test`, `sandbox`
- `status`: One of `active`, `suspended`, `closed`, `pending`

#### GET /api/v1/accounts/

List accounts with filtering and pagination.

**Query Parameters:**
- `page` (default: 1): Page number
- `page_size` (default: 50, max: 100): Items per page
- `owner_team`: Filter by team
- `environment`: Filter by environment
- `status`: Filter by status

**Example:**
```
GET /api/v1/accounts/?owner_team=quant-team-a&environment=prod&page=1&page_size=20
```

**Response:** `200 OK`
```json
{
  "total": 42,
  "accounts": [
    {
      "id": 1,
      "aws_account_id": "123456789012",
      "account_name": "production-quant-team-a",
      ...
    }
  ],
  "page": 1,
  "page_size": 20
}
```

#### GET /api/v1/accounts/{account_id}

Get account by internal ID.

**Response:** `200 OK`
```json
{
  "id": 1,
  "aws_account_id": "123456789012",
  "account_name": "production-quant-team-a",
  ...
}
```

**Error:** `404 Not Found`
```json
{
  "detail": "Account with ID 999 not found"
}
```

#### GET /api/v1/accounts/by-aws-id/{aws_account_id}

Get account by AWS account ID.

**Example:**
```
GET /api/v1/accounts/by-aws-id/123456789012
```

**Response:** `200 OK` (same as above)

#### PUT /api/v1/accounts/{account_id}

Update an account. All fields are optional.

**Request Body:**
```json
{
  "status": "suspended",
  "metadata": {
    "suspension_reason": "billing issue",
    "suspended_at": "2024-10-18"
  }
}
```

**Response:** `200 OK`
```json
{
  "id": 1,
  "aws_account_id": "123456789012",
  "status": "suspended",
  "metadata": {
    "suspension_reason": "billing issue",
    "suspended_at": "2024-10-18",
    "contact_email": "team-a@example.com"
  },
  ...
}
```

#### DELETE /api/v1/accounts/{account_id}

Delete an account.

**Response:** `204 No Content`

---

### AWS Actions

#### GET /api/v1/actions/

List all available AWS actions.

**Response:** `200 OK`
```json
{
  "total": 3,
  "actions": [
    {
      "action_type": "list_resources",
      "description": "List all resources in an AWS account (EC2 instances, S3 buckets, RDS instances)"
    },
    {
      "action_type": "apply_tags",
      "description": "Apply or update tags on an AWS account"
    },
    {
      "action_type": "get_cost_data",
      "description": "Get cost and usage data for an AWS account"
    }
  ]
}
```

#### POST /api/v1/actions/{aws_account_id}/execute

Execute an AWS action on a specific account.

**Path Parameters:**
- `aws_account_id`: 12-digit AWS account ID

**Request Body:**
```json
{
  "action_type": "list_resources",
  "parameters": {}
}
```

**Response:** `200 OK`
```json
{
  "action_type": "list_resources",
  "status": "success",
  "result": {
    "ec2_instances": [...],
    "s3_buckets": [...],
    "rds_instances": [...],
    "summary": {
      "ec2_instance_count": 5,
      "s3_bucket_count": 12,
      "rds_instance_count": 2,
      "total_resources": 19
    }
  },
  "error": null,
  "execution_time_ms": 1234.56
}
```

---

## Action Reference

### list_resources

List EC2 instances, S3 buckets, and RDS instances.

**Parameters:** None

**Example Request:**
```json
{
  "action_type": "list_resources",
  "parameters": {}
}
```

**Example Response:**
```json
{
  "action_type": "list_resources",
  "status": "success",
  "result": {
    "ec2_instances": [
      {
        "instance_id": "i-1234567890abcdef0",
        "instance_type": "t3.medium",
        "state": "running",
        "launch_time": "2024-10-01T10:00:00Z",
        "availability_zone": "us-east-1a",
        "tags": {
          "Name": "web-server-1",
          "Environment": "production"
        }
      }
    ],
    "s3_buckets": [
      {
        "name": "my-production-bucket",
        "creation_date": "2024-01-15T08:30:00Z",
        "region": "us-east-1"
      }
    ],
    "rds_instances": [
      {
        "db_instance_identifier": "prod-database",
        "db_instance_class": "db.t3.medium",
        "engine": "postgres",
        "engine_version": "14.7",
        "status": "available",
        "availability_zone": "us-east-1a",
        "allocated_storage": 100
      }
    ],
    "summary": {
      "ec2_instance_count": 1,
      "s3_bucket_count": 1,
      "rds_instance_count": 1,
      "total_resources": 3
    }
  },
  "execution_time_ms": 2341.23
}
```

### apply_tags

Apply tags to an AWS account via Organizations.

**Parameters:**
- `tags` (required): Dictionary of tag key-value pairs

**Example Request:**
```json
{
  "action_type": "apply_tags",
  "parameters": {
    "tags": {
      "Environment": "Production",
      "Team": "QuantA",
      "CostCenter": "CC-1234"
    }
  }
}
```

**Example Response:**
```json
{
  "action_type": "apply_tags",
  "status": "success",
  "result": {
    "status": "success",
    "applied_tags": {
      "Environment": "Production",
      "Team": "QuantA",
      "CostCenter": "CC-1234"
    },
    "current_tags": {
      "Environment": "Production",
      "Team": "QuantA",
      "CostCenter": "CC-1234",
      "ManagedBy": "Heimdall"
    },
    "message": "Successfully applied 3 tag(s) to account"
  },
  "execution_time_ms": 456.78
}
```

### get_cost_data

Get cost and usage data from Cost Explorer.

**Parameters:**
- `start_date` (optional, default: 30 days ago): Start date (YYYY-MM-DD)
- `end_date` (optional, default: today): End date (YYYY-MM-DD)
- `granularity` (optional, default: MONTHLY): DAILY, MONTHLY, or HOURLY
- `metrics` (optional, default: ["UnblendedCost"]): Cost metrics to retrieve

**Example Request:**
```json
{
  "action_type": "get_cost_data",
  "parameters": {
    "start_date": "2024-10-01",
    "end_date": "2024-10-31",
    "granularity": "MONTHLY"
  }
}
```

**Example Response:**
```json
{
  "action_type": "get_cost_data",
  "status": "success",
  "result": {
    "status": "success",
    "aws_account_id": "123456789012",
    "time_period": {
      "start": "2024-10-01",
      "end": "2024-10-31"
    },
    "granularity": "MONTHLY",
    "total_cost": 1234.56,
    "currency": "USD",
    "results_by_time": [
      {
        "start_date": "2024-10-01",
        "end_date": "2024-10-31",
        "total": 1234.56,
        "services": [
          {
            "service": "Amazon Elastic Compute Cloud",
            "cost": 456.78,
            "currency": "USD"
          },
          {
            "service": "Amazon Simple Storage Service",
            "cost": 123.45,
            "currency": "USD"
          }
        ]
      }
    ]
  },
  "execution_time_ms": 891.23
}
```

---

## Error Responses

### 401 Unauthorized

Missing or invalid API key.

```json
{
  "detail": "Missing API key"
}
```

```json
{
  "detail": "Invalid API key"
}
```

### 404 Not Found

Resource not found.

```json
{
  "detail": "Account with ID 999 not found"
}
```

### 409 Conflict

Resource already exists.

```json
{
  "detail": "Account with AWS account ID 123456789012 already exists"
}
```

### 422 Validation Error

Request validation failed.

```json
{
  "detail": [
    {
      "loc": ["body", "aws_account_id"],
      "msg": "AWS account ID must be exactly 12 digits",
      "type": "value_error"
    }
  ]
}
```

### 500 Internal Server Error

Server error.

```json
{
  "detail": "Internal server error"
}
```

---

## Rate Limiting

Currently no rate limiting is implemented. Consider implementing rate limiting in production:
- Per API key
- Per IP address
- Per endpoint

---

## Pagination

List endpoints support pagination:

```
GET /api/v1/accounts/?page=2&page_size=50
```

Response includes pagination metadata:

```json
{
  "total": 150,
  "accounts": [...],
  "page": 2,
  "page_size": 50
}
```

Calculate total pages: `ceil(total / page_size)`

---

## Best Practices

1. **Caching**: Cache account list responses
2. **Error Handling**: Always check `status` field in action responses
3. **Timeouts**: Set reasonable timeout values for action executions
4. **Retries**: Implement exponential backoff for transient failures
5. **Logging**: Log all API calls for audit purposes