#!/bin/bash

# Test script for AWS Heimdall API
# Usage: ./scripts/test_api.sh

set -e

API_URL="${API_URL:-http://localhost:8000}"
API_KEY="${API_KEY:-dev-key-1}"

echo "Testing AWS Heimdall API at $API_URL"
echo "================================================"
echo ""

# Test health endpoint
echo "1. Testing health endpoint..."
curl -s "$API_URL/health" | jq .
echo ""

# Test readiness endpoint
echo "2. Testing readiness endpoint..."
curl -s "$API_URL/api/v1/health/ready" | jq .
echo ""

# Test authentication (should fail)
echo "3. Testing authentication (should fail without API key)..."
curl -s "$API_URL/api/v1/accounts/" | jq .
echo ""

# Test listing accounts
echo "4. Testing list accounts (with API key)..."
curl -s -H "X-API-Key: $API_KEY" "$API_URL/api/v1/accounts/" | jq .
echo ""

# Test creating an account
echo "5. Testing create account..."
curl -s -X POST "$API_URL/api/v1/accounts/" \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "aws_account_id": "123456789012",
    "account_name": "test-account",
    "owner_team": "test-team",
    "environment": "dev",
    "status": "active",
    "tags": {
      "purpose": "testing"
    }
  }' | jq .
echo ""

# Test listing available actions
echo "6. Testing list available actions..."
curl -s -H "X-API-Key: $API_KEY" "$API_URL/api/v1/actions/" | jq .
echo ""

echo "================================================"
echo "API tests completed!"
