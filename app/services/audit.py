"""Audit logging service."""

from typing import Optional, Dict, Any
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.core.logging import get_logger

logger = get_logger(__name__)


class AuditService:
    """Service for managing audit logs."""

    @staticmethod
    async def log_operation(
        db: AsyncSession,
        operation: str,
        resource_type: str,
        status: str,
        resource_id: Optional[str] = None,
        aws_account_id: Optional[str] = None,
        user: Optional[str] = None,
        api_key_id: Optional[str] = None,
        request_data: Optional[Dict[str, Any]] = None,
        response_data: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditLog:
        """
        Create an audit log entry.

        Args:
            db: Database session
            operation: Operation being performed
            resource_type: Type of resource
            status: Operation status (success, error, etc.)
            resource_id: Optional resource identifier
            aws_account_id: Optional AWS account ID
            user: Optional user identifier
            api_key_id: Optional API key identifier
            request_data: Optional request data
            response_data: Optional response data
            error_message: Optional error message
            ip_address: Optional client IP address
            user_agent: Optional user agent string

        Returns:
            The created audit log entry
        """
        audit_log = AuditLog(
            timestamp=datetime.utcnow(),
            operation=operation,
            resource_type=resource_type,
            resource_id=resource_id,
            aws_account_id=aws_account_id,
            user=user,
            api_key_id=api_key_id,
            request_data=request_data,
            response_data=response_data,
            status=status,
            error_message=error_message,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        db.add(audit_log)
        await db.flush()

        logger.info(
            "audit_log_created",
            operation=operation,
            resource_type=resource_type,
            status=status,
            audit_log_id=audit_log.id,
        )

        return audit_log

    @staticmethod
    async def log_account_operation(
        db: AsyncSession,
        operation: str,
        account_id: int,
        aws_account_id: str,
        status: str,
        user: Optional[str] = None,
        request_data: Optional[Dict[str, Any]] = None,
        response_data: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None,
    ) -> AuditLog:
        """
        Create an audit log entry for account operations.

        Args:
            db: Database session
            operation: Operation being performed
            account_id: Account database ID
            aws_account_id: AWS account ID
            status: Operation status
            user: Optional user identifier
            request_data: Optional request data
            response_data: Optional response data
            error_message: Optional error message

        Returns:
            The created audit log entry
        """
        return await AuditService.log_operation(
            db=db,
            operation=operation,
            resource_type="account",
            resource_id=str(account_id),
            aws_account_id=aws_account_id,
            status=status,
            user=user,
            request_data=request_data,
            response_data=response_data,
            error_message=error_message,
        )

    @staticmethod
    async def log_aws_action(
        db: AsyncSession,
        action_type: str,
        aws_account_id: str,
        status: str,
        user: Optional[str] = None,
        request_data: Optional[Dict[str, Any]] = None,
        response_data: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None,
    ) -> AuditLog:
        """
        Create an audit log entry for AWS actions.

        Args:
            db: Database session
            action_type: Type of AWS action
            aws_account_id: AWS account ID
            status: Operation status
            user: Optional user identifier
            request_data: Optional request data
            response_data: Optional response data
            error_message: Optional error message

        Returns:
            The created audit log entry
        """
        return await AuditService.log_operation(
            db=db,
            operation=f"aws_action_{action_type}",
            resource_type="aws_action",
            aws_account_id=aws_account_id,
            status=status,
            user=user,
            request_data=request_data,
            response_data=response_data,
            error_message=error_message,
        )