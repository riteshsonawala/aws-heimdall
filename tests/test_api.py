"""Tests for API endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check():
    """Test basic health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "aws-heimdall"


def test_api_key_required():
    """Test that API key is required for protected endpoints."""
    response = client.get("/api/v1/accounts/")
    assert response.status_code == 401
    assert "Missing API key" in response.json()["detail"]


def test_invalid_api_key():
    """Test that invalid API key is rejected."""
    response = client.get(
        "/api/v1/accounts/",
        headers={"X-API-Key": "invalid-key"}
    )
    assert response.status_code == 401
    assert "Invalid API key" in response.json()["detail"]


# Add more tests for account CRUD operations
# Note: These would need a test database setup