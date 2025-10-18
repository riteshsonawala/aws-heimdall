"""AWS action schemas."""

from typing import Optional, Dict, Any

from pydantic import BaseModel, Field


class ActionRequest(BaseModel):
    """Schema for AWS action request."""

    action_type: str = Field(..., description="Type of action to perform")
    parameters: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Action-specific parameters"
    )


class ActionResponse(BaseModel):
    """Schema for AWS action response."""

    action_type: str
    status: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    execution_time_ms: Optional[float] = None