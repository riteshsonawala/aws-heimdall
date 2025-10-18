"""Audit log schemas."""

from datetime import datetime
from typing import Optional, Dict, Any

from pydantic import BaseModel


class AuditLogResponse(BaseModel):
    """Schema for audit log response."""

    id: int
    timestamp: datetime
    user: Optional[str]
    operation: str
    resource_type: str
    resource_id: Optional[str]
    aws_account_id: Optional[str]
    status: str
    error_message: Optional[str]
    request_data: Optional[Dict[str, Any]]
    response_data: Optional[Dict[str, Any]]

    model_config = {"from_attributes": True}