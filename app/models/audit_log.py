"""Audit log database model."""

from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, String, DateTime, Text, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AuditLog(Base):
    """Audit log for tracking all operations."""

    __tablename__ = "audit_logs"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # Request Information
    timestamp: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow, index=True
    )
    user: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    api_key_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Operation Details
    operation: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    resource_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)

    # AWS Context
    aws_account_id: Mapped[Optional[str]] = mapped_column(
        String(12), nullable=True, index=True
    )

    # Request/Response
    request_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    response_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Status
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Additional context
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Indexes for common query patterns
    __table_args__ = (
        Index("ix_audit_logs_timestamp_operation", "timestamp", "operation"),
        Index("ix_audit_logs_account_operation", "aws_account_id", "operation"),
        Index("ix_audit_logs_user_timestamp", "user", "timestamp"),
    )

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, operation={self.operation}, status={self.status})>"