"""AWS client service for cross-account operations."""

from typing import Optional, Dict, Any
from contextlib import asynccontextmanager

import boto3
from botocore.exceptions import ClientError, BotoCoreError

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class AWSClientService:
    """Service for managing AWS clients with cross-account role assumption."""

    def __init__(self):
        """Initialize AWS client service."""
        self._session = boto3.Session()

    def get_client(self, service_name: str, region: Optional[str] = None):
        """
        Get AWS client for a service.

        Args:
            service_name: AWS service name (e.g., 'ec2', 's3', 'organizations')
            region: AWS region (defaults to configured region)

        Returns:
            Boto3 client
        """
        return self._session.client(
            service_name,
            region_name=region or settings.aws_default_region,
        )

    def assume_role(
        self,
        aws_account_id: str,
        role_name: Optional[str] = None,
        session_name: Optional[str] = None,
        duration: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Assume a role in a target AWS account.

        Args:
            aws_account_id: Target AWS account ID
            role_name: IAM role name to assume (defaults to configured role)
            session_name: Optional session name
            duration: Optional session duration in seconds

        Returns:
            Temporary credentials dictionary

        Raises:
            ClientError: If role assumption fails
        """
        role_name = role_name or settings.aws_assume_role_name
        role_arn = f"arn:aws:iam::{aws_account_id}:role/{role_name}"
        session_name = session_name or f"heimdall-{aws_account_id}"
        duration = duration or settings.aws_session_duration

        try:
            sts_client = self.get_client("sts")
            response = sts_client.assume_role(
                RoleArn=role_arn,
                RoleSessionName=session_name,
                DurationSeconds=duration,
            )

            credentials = response["Credentials"]
            logger.info(
                "role_assumed",
                aws_account_id=aws_account_id,
                role_arn=role_arn,
                session_name=session_name,
            )

            return {
                "access_key_id": credentials["AccessKeyId"],
                "secret_access_key": credentials["SecretAccessKey"],
                "session_token": credentials["SessionToken"],
                "expiration": credentials["Expiration"].isoformat(),
            }

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            logger.error(
                "role_assumption_failed",
                aws_account_id=aws_account_id,
                role_arn=role_arn,
                error_code=error_code,
                error=str(e),
            )
            raise

    def get_cross_account_client(
        self,
        service_name: str,
        aws_account_id: str,
        role_name: Optional[str] = None,
        region: Optional[str] = None,
    ):
        """
        Get AWS client for a service in a different account.

        Args:
            service_name: AWS service name
            aws_account_id: Target AWS account ID
            role_name: Optional role name (defaults to configured role)
            region: Optional AWS region

        Returns:
            Boto3 client with assumed role credentials
        """
        credentials = self.assume_role(
            aws_account_id=aws_account_id,
            role_name=role_name,
        )

        return boto3.client(
            service_name,
            region_name=region or settings.aws_default_region,
            aws_access_key_id=credentials["access_key_id"],
            aws_secret_access_key=credentials["secret_access_key"],
            aws_session_token=credentials["session_token"],
        )

    @asynccontextmanager
    async def cross_account_session(
        self,
        aws_account_id: str,
        role_name: Optional[str] = None,
    ):
        """
        Context manager for cross-account operations.

        Args:
            aws_account_id: Target AWS account ID
            role_name: Optional role name

        Yields:
            Function to create service clients with assumed role

        Usage:
            async with aws_service.cross_account_session(account_id) as get_client:
                ec2 = get_client('ec2')
                instances = ec2.describe_instances()
        """
        credentials = self.assume_role(
            aws_account_id=aws_account_id,
            role_name=role_name,
        )

        def get_client(service_name: str, region: Optional[str] = None):
            return boto3.client(
                service_name,
                region_name=region or settings.aws_default_region,
                aws_access_key_id=credentials["access_key_id"],
                aws_secret_access_key=credentials["secret_access_key"],
                aws_session_token=credentials["session_token"],
            )

        try:
            yield get_client
        finally:
            # Cleanup if needed
            pass

    def verify_credentials(self) -> Dict[str, Any]:
        """
        Verify AWS credentials by calling STS GetCallerIdentity.

        Returns:
            Caller identity information

        Raises:
            ClientError: If credentials are invalid
        """
        try:
            sts_client = self.get_client("sts")
            response = sts_client.get_caller_identity()

            logger.info(
                "credentials_verified",
                account_id=response["Account"],
                arn=response["Arn"],
            )

            return {
                "account_id": response["Account"],
                "arn": response["Arn"],
                "user_id": response["UserId"],
            }

        except (ClientError, BotoCoreError) as e:
            logger.error("credentials_verification_failed", error=str(e))
            raise


# Global AWS client service instance
aws_client_service = AWSClientService()