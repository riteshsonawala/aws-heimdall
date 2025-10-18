"""AWS actions API endpoints."""

import time
from typing import Dict, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.middleware.auth import api_key_auth
from app.schemas.aws_action import ActionRequest, ActionResponse
from app.actions import action_registry
from app.services.audit import AuditService
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/")
async def list_available_actions(
    api_key: str = Depends(api_key_auth),
) -> Dict[str, Any]:
    """
    List all available AWS actions.

    Args:
        api_key: Validated API key

    Returns:
        Dictionary of available actions
    """
    actions = action_registry.list_actions()

    logger.info("actions_listed", count=len(actions))

    return {
        "total": len(actions),
        "actions": [
            {"action_type": action_type, "description": description}
            for action_type, description in actions.items()
        ],
    }


@router.post("/{aws_account_id}/execute", response_model=ActionResponse)
async def execute_action(
    aws_account_id: str,
    action_request: ActionRequest,
    db: AsyncSession = Depends(get_db),
    api_key: str = Depends(api_key_auth),
) -> ActionResponse:
    """
    Execute an AWS action on a specific account.

    Args:
        aws_account_id: Target AWS account ID
        action_request: Action request data
        db: Database session
        api_key: Validated API key

    Returns:
        Action execution result

    Raises:
        HTTPException: If action type is invalid or execution fails
    """
    action_type = action_request.action_type
    parameters = action_request.parameters

    logger.info(
        "action_execution_requested",
        action_type=action_type,
        aws_account_id=aws_account_id,
    )

    # Validate AWS account ID format
    if not aws_account_id.isdigit() or len(aws_account_id) != 12:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid AWS account ID format",
        )

    start_time = time.time()
    action_status = "success"
    result = None
    error = None

    try:
        # Create action instance
        try:
            action = action_registry.create_action(
                action_type=action_type,
                aws_account_id=aws_account_id,
                parameters=parameters,
            )
        except ValueError as e:
            logger.warning(
                "invalid_action_type",
                action_type=action_type,
                error=str(e),
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )

        # Execute action
        result = await action.run()

        # Log successful execution
        await AuditService.log_aws_action(
            db=db,
            action_type=action_type,
            aws_account_id=aws_account_id,
            status="success",
            request_data={"parameters": parameters},
            response_data=result,
        )

    except HTTPException:
        raise

    except Exception as e:
        action_status = "error"
        error = str(e)

        logger.error(
            "action_execution_failed",
            action_type=action_type,
            aws_account_id=aws_account_id,
            error=error,
        )

        # Log failed execution
        await AuditService.log_aws_action(
            db=db,
            action_type=action_type,
            aws_account_id=aws_account_id,
            status="error",
            request_data={"parameters": parameters},
            error_message=error,
        )

    execution_time_ms = (time.time() - start_time) * 1000

    return ActionResponse(
        action_type=action_type,
        status=action_status,
        result=result,
        error=error,
        execution_time_ms=round(execution_time_ms, 2),
    )