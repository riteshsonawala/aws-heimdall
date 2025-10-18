"""AWS Organizations service."""

from typing import List, Dict, Any, Optional

from botocore.exceptions import ClientError

from app.services.aws_client import aws_client_service
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class AWSOrganizationsService:
    """Service for interacting with AWS Organizations."""

    def __init__(self):
        """Initialize Organizations service."""
        self.enabled = settings.aws_organizations_enabled

    def list_accounts(self) -> List[Dict[str, Any]]:
        """
        List all accounts in the AWS Organization.

        Returns:
            List of account dictionaries

        Raises:
            ClientError: If Organizations API call fails
        """
        if not self.enabled:
            logger.warning("organizations_disabled")
            return []

        try:
            org_client = aws_client_service.get_client("organizations")
            accounts = []
            paginator = org_client.get_paginator("list_accounts")

            for page in paginator.paginate():
                for account in page["Accounts"]:
                    accounts.append({
                        "id": account["Id"],
                        "name": account["Name"],
                        "email": account["Email"],
                        "status": account["Status"],
                        "joined_method": account["JoinedMethod"],
                        "joined_timestamp": account["JoinedTimestamp"].isoformat(),
                    })

            logger.info("organizations_accounts_listed", count=len(accounts))
            return accounts

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            logger.error(
                "organizations_list_accounts_failed",
                error_code=error_code,
                error=str(e),
            )
            raise

    def get_account(self, account_id: str) -> Optional[Dict[str, Any]]:
        """
        Get details for a specific account from AWS Organizations.

        Args:
            account_id: AWS account ID

        Returns:
            Account details dictionary or None if not found

        Raises:
            ClientError: If Organizations API call fails
        """
        if not self.enabled:
            logger.warning("organizations_disabled")
            return None

        try:
            org_client = aws_client_service.get_client("organizations")
            response = org_client.describe_account(AccountId=account_id)
            account = response["Account"]

            logger.info("organizations_account_retrieved", account_id=account_id)

            return {
                "id": account["Id"],
                "name": account["Name"],
                "email": account["Email"],
                "status": account["Status"],
                "joined_method": account["JoinedMethod"],
                "joined_timestamp": account["JoinedTimestamp"].isoformat(),
            }

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            if error_code == "AccountNotFoundException":
                logger.warning("organizations_account_not_found", account_id=account_id)
                return None
            logger.error(
                "organizations_describe_account_failed",
                account_id=account_id,
                error_code=error_code,
                error=str(e),
            )
            raise

    def get_account_parents(self, account_id: str) -> List[Dict[str, Any]]:
        """
        Get parent organizational units for an account.

        Args:
            account_id: AWS account ID

        Returns:
            List of parent OU dictionaries

        Raises:
            ClientError: If Organizations API call fails
        """
        if not self.enabled:
            logger.warning("organizations_disabled")
            return []

        try:
            org_client = aws_client_service.get_client("organizations")
            response = org_client.list_parents(ChildId=account_id)
            parents = []

            for parent in response.get("Parents", []):
                parents.append({
                    "id": parent["Id"],
                    "type": parent["Type"],
                })

            logger.info(
                "organizations_account_parents_retrieved",
                account_id=account_id,
                count=len(parents),
            )

            return parents

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            logger.error(
                "organizations_list_parents_failed",
                account_id=account_id,
                error_code=error_code,
                error=str(e),
            )
            raise

    def list_tags_for_resource(self, resource_id: str) -> Dict[str, str]:
        """
        List tags for an AWS Organizations resource.

        Args:
            resource_id: Resource ID (account ID, OU ID, etc.)

        Returns:
            Dictionary of tag key-value pairs

        Raises:
            ClientError: If Organizations API call fails
        """
        if not self.enabled:
            logger.warning("organizations_disabled")
            return {}

        try:
            org_client = aws_client_service.get_client("organizations")
            response = org_client.list_tags_for_resource(ResourceId=resource_id)
            tags = {tag["Key"]: tag["Value"] for tag in response.get("Tags", [])}

            logger.info(
                "organizations_tags_retrieved",
                resource_id=resource_id,
                tag_count=len(tags),
            )

            return tags

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            logger.error(
                "organizations_list_tags_failed",
                resource_id=resource_id,
                error_code=error_code,
                error=str(e),
            )
            raise


# Global Organizations service instance
aws_organizations_service = AWSOrganizationsService()