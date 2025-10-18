"""Health check API endpoints."""

from typing import Dict, Any

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.core.config import settings
from app.core.logging import get_logger
from app.services.aws_client import aws_client_service

logger = get_logger(__name__)
router = APIRouter()


@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Basic health check endpoint.

    Returns:
        Health status information
    """
    return {
        "status": "healthy",
        "service": "aws-heimdall",
        "version": settings.api_version,
        "environment": settings.environment,
    }


@router.get("/health/ready")
async def readiness_check(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """
    Readiness check endpoint (includes database check).

    Args:
        db: Database session

    Returns:
        Readiness status information
    """
    db_status = "healthy"
    try:
        # Test database connection
        await db.execute(text("SELECT 1"))
    except Exception as e:
        logger.error("database_health_check_failed", error=str(e))
        db_status = "unhealthy"

    # Check AWS credentials
    aws_status = "healthy"
    aws_info = None
    try:
        aws_info = aws_client_service.verify_credentials()
    except Exception as e:
        logger.error("aws_credentials_check_failed", error=str(e))
        aws_status = "unhealthy"

    overall_status = "ready" if (db_status == "healthy" and aws_status == "healthy") else "not_ready"

    return {
        "status": overall_status,
        "service": "aws-heimdall",
        "version": settings.api_version,
        "environment": settings.environment,
        "checks": {
            "database": db_status,
            "aws_credentials": aws_status,
        },
        "aws_identity": aws_info if aws_status == "healthy" else None,
    }