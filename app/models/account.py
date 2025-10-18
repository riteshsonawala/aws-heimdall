"""Account database model."""

from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, String, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Account(Base):
    """AWS Account model."""

    __tablename__ = "accounts"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # AWS Account Information
    aws_account_id: Mapped[str] = mapped_column(
        String(12), unique=True, index=True, nullable=False
    )
    account_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # Organizational Information
    owner_team: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    environment: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    cost_center: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Status
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="active", index=True
    )

    # Custom metadata (stored as JSON)
    metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    tags: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)

    # IAM Role Configuration
    assume_role_arn: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Indexes for common query patterns
    __table_args__ = (
        Index("ix_accounts_team_env", "owner_team", "environment"),
        Index("ix_accounts_status_env", "status", "environment"),
    )

    def __repr__(self) -> str:
        return f"<Account(id={self.id}, aws_account_id={self.aws_account_id}, name={self.account_name})>"