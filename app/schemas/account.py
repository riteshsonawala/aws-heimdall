"""Account schemas for request/response validation."""

from datetime import datetime
from typing import Optional, Dict, Any, List

from pydantic import BaseModel, Field, field_validator


class AccountBase(BaseModel):
    """Base account schema."""

    account_name: str = Field(..., min_length=1, max_length=255)
    owner_team: str = Field(..., min_length=1, max_length=255)
    environment: str = Field(..., min_length=1, max_length=50)
    cost_center: Optional[str] = Field(None, max_length=100)
    status: str = Field(default="active", max_length=50)
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    tags: Optional[Dict[str, str]] = Field(default_factory=dict)
    assume_role_arn: Optional[str] = Field(None, max_length=255)

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment is one of the allowed values."""
        allowed = {"dev", "staging", "prod", "test", "sandbox"}
        if v.lower() not in allowed:
            raise ValueError(f"Environment must be one of: {', '.join(allowed)}")
        return v.lower()

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        """Validate status is one of the allowed values."""
        allowed = {"active", "suspended", "closed", "pending"}
        if v.lower() not in allowed:
            raise ValueError(f"Status must be one of: {', '.join(allowed)}")
        return v.lower()


class AccountCreate(AccountBase):
    """Schema for creating a new account."""

    aws_account_id: str = Field(..., min_length=12, max_length=12)

    @field_validator("aws_account_id")
    @classmethod
    def validate_aws_account_id(cls, v: str) -> str:
        """Validate AWS account ID is numeric."""
        if not v.isdigit():
            raise ValueError("AWS account ID must be a 12-digit number")
        if len(v) != 12:
            raise ValueError("AWS account ID must be exactly 12 digits")
        return v


class AccountUpdate(BaseModel):
    """Schema for updating an account."""

    account_name: Optional[str] = Field(None, min_length=1, max_length=255)
    owner_team: Optional[str] = Field(None, min_length=1, max_length=255)
    environment: Optional[str] = Field(None, min_length=1, max_length=50)
    cost_center: Optional[str] = Field(None, max_length=100)
    status: Optional[str] = Field(None, max_length=50)
    metadata: Optional[Dict[str, Any]] = None
    tags: Optional[Dict[str, str]] = None
    assume_role_arn: Optional[str] = Field(None, max_length=255)

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: Optional[str]) -> Optional[str]:
        """Validate environment if provided."""
        if v is None:
            return v
        allowed = {"dev", "staging", "prod", "test", "sandbox"}
        if v.lower() not in allowed:
            raise ValueError(f"Environment must be one of: {', '.join(allowed)}")
        return v.lower()

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        """Validate status if provided."""
        if v is None:
            return v
        allowed = {"active", "suspended", "closed", "pending"}
        if v.lower() not in allowed:
            raise ValueError(f"Status must be one of: {', '.join(allowed)}")
        return v.lower()


class AccountResponse(AccountBase):
    """Schema for account response."""

    id: int
    aws_account_id: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AccountListResponse(BaseModel):
    """Schema for paginated account list response."""

    total: int
    accounts: List[AccountResponse]
    page: int
    page_size: int