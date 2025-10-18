
"""Account management API endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.middleware.auth import api_key_auth
from app.models.account import Account
from app.schemas.account import (
    AccountCreate,
    AccountUpdate,
    AccountResponse,
    AccountListResponse,
)
from app.services.audit import AuditService
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.post("/", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
async def create_account(
    account_data: AccountCreate,
    db: AsyncSession = Depends(get_db),
    api_key: str = Depends(api_key_auth),
) -> Account:
    """
    Create a new AWS account in the registry.

    Args:
        account_data: Account creation data
        db: Database session
        api_key: Validated API key

    Returns:
        The created account

    Raises:
        HTTPException: If account with same AWS account ID already exists
    """
    # Check if account already exists
    result = await db.execute(
        select(Account).where(Account.aws_account_id == account_data.aws_account_id)
    )
    existing_account = result.scalar_one_or_none()

    if existing_account:
        logger.warning(
            "account_already_exists",
            aws_account_id=account_data.aws_account_id
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Account with AWS account ID {account_data.aws_account_id} already exists",
        )

    # Create new account
    new_account = Account(**account_data.model_dump())
    db.add(new_account)
    await db.flush()

    # Log the operation
    await AuditService.log_account_operation(
        db=db,
        operation="create_account",
        account_id=new_account.id,
        aws_account_id=new_account.aws_account_id,
        status="success",
        request_data=account_data.model_dump(),
    )

    await db.commit()
    await db.refresh(new_account)

    logger.info(
        "account_created",
        account_id=new_account.id,
        aws_account_id=new_account.aws_account_id,
    )

    return new_account


@router.get("/", response_model=AccountListResponse)
async def list_accounts(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=100, description="Items per page"),
    owner_team: Optional[str] = Query(None, description="Filter by owner team"),
    environment: Optional[str] = Query(None, description="Filter by environment"),
    status: Optional[str] = Query(None, description="Filter by status"),
    db: AsyncSession = Depends(get_db),
    api_key: str = Depends(api_key_auth),
) -> AccountListResponse:
    """
    List accounts with optional filtering and pagination.

    Args:
        page: Page number (starting from 1)
        page_size: Number of items per page
        owner_team: Optional team filter
        environment: Optional environment filter
        status: Optional status filter
        db: Database session
        api_key: Validated API key

    Returns:
        Paginated list of accounts
    """
    # Build query with filters
    query = select(Account)

    if owner_team:
        query = query.where(Account.owner_team == owner_team)
    if environment:
        query = query.where(Account.environment == environment)
    if status:
        query = query.where(Account.status == status)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size).order_by(Account.created_at.desc())

    # Execute query
    result = await db.execute(query)
    accounts = result.scalars().all()

    logger.info(
        "accounts_listed",
        total=total,
        page=page,
        page_size=page_size,
        filters={"owner_team": owner_team, "environment": environment, "status": status},
    )

    return AccountListResponse(
        total=total,
        accounts=list(accounts),
        page=page,
        page_size=page_size,
    )


@router.get("/{account_id}", response_model=AccountResponse)
async def get_account(
    account_id: int,
    db: AsyncSession = Depends(get_db),
    api_key: str = Depends(api_key_auth),
) -> Account:
    """
    Get account by ID.

    Args:
        account_id: Account ID
        db: Database session
        api_key: Validated API key

    Returns:
        The requested account

    Raises:
        HTTPException: If account not found
    """
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()

    if not account:
        logger.warning("account_not_found", account_id=account_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Account with ID {account_id} not found",
        )

    logger.info("account_retrieved", account_id=account_id)
    return account


@router.get("/by-aws-id/{aws_account_id}", response_model=AccountResponse)
async def get_account_by_aws_id(
    aws_account_id: str,
    db: AsyncSession = Depends(get_db),
    api_key: str = Depends(api_key_auth),
) -> Account:
    """
    Get account by AWS account ID.

    Args:
        aws_account_id: AWS account ID
        db: Database session
        api_key: Validated API key

    Returns:
        The requested account

    Raises:
        HTTPException: If account not found
    """
    result = await db.execute(
        select(Account).where(Account.aws_account_id == aws_account_id)
    )
    account = result.scalar_one_or_none()

    if not account:
        logger.warning("account_not_found", aws_account_id=aws_account_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Account with AWS ID {aws_account_id} not found",
        )

    logger.info("account_retrieved", aws_account_id=aws_account_id)
    return account


@router.put("/{account_id}", response_model=AccountResponse)
async def update_account(
    account_id: int,
    account_data: AccountUpdate,
    db: AsyncSession = Depends(get_db),
    api_key: str = Depends(api_key_auth),
) -> Account:
    """
    Update an account.

    Args:
        account_id: Account ID
        account_data: Account update data
        db: Database session
        api_key: Validated API key

    Returns:
        The updated account

    Raises:
        HTTPException: If account not found
    """
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()

    if not account:
        logger.warning("account_not_found", account_id=account_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Account with ID {account_id} not found",
        )

    # Update account fields
    update_data = account_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(account, field, value)

    await db.flush()

    # Log the operation
    await AuditService.log_account_operation(
        db=db,
        operation="update_account",
        account_id=account.id,
        aws_account_id=account.aws_account_id,
        status="success",
        request_data=update_data,
    )

    await db.commit()
    await db.refresh(account)

    logger.info("account_updated", account_id=account_id)
    return account


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(
    account_id: int,
    db: AsyncSession = Depends(get_db),
    api_key: str = Depends(api_key_auth),
) -> None:
    """
    Delete an account.

    Args:
        account_id: Account ID
        db: Database session
        api_key: Validated API key

    Raises:
        HTTPException: If account not found
    """
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()

    if not account:
        logger.warning("account_not_found", account_id=account_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Account with ID {account_id} not found",
        )

    aws_account_id = account.aws_account_id

    # Log the operation before deletion
    await AuditService.log_account_operation(
        db=db,
        operation="delete_account",
        account_id=account.id,
        aws_account_id=aws_account_id,
        status="success",
    )

    await db.delete(account)
    await db.commit()

    logger.info("account_deleted", account_id=account_id, aws_account_id=aws_account_id)