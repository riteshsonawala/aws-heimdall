"""Action to apply tags to an AWS account."""

from typing import Dict, Any

from botocore.exceptions import ClientError

from app.actions.base import BaseAction
from app.services.aws_organizations import aws_organizations_service
from app.core.logging import get_logger

logger = get_logger(__name__)


class ApplyTagsAction(BaseAction):
    """Apply tags to an AWS account in Organizations."""

    action_type = "apply_tags"
    description = "Apply or update tags on an AWS account"

    def validate_parameters(self) -> None:
        """Validate action parameters."""
        if "tags" not in self.parameters:
            raise ValueError("Missing required parameter: tags")

        tags = self.parameters["tags"]
        if not isinstance(tags, dict):
            raise ValueError("Parameter 'tags' must be a dictionary")

        if not tags:
            raise ValueError("Parameter 'tags' cannot be empty")

        # Validate tag keys and values
        for key, value in tags.items():
            if not isinstance(key, str) or not isinstance(value, str):
                raise ValueError("Tag keys and values must be strings")
            if not key:
                raise ValueError("Tag keys cannot be empty")

    async def execute(self) -> Dict[str, Any]:
        """
        Execute the apply tags action.

        Returns:
            Dictionary containing applied tags and status
        """
        tags = self.parameters["tags"]

        try:
            # Check if Organizations is enabled
            if not aws_organizations_service.enabled:
                logger.warning(
                    "organizations_disabled_for_tagging",
                    aws_account_id=self.aws_account_id,
                )
                return {
                    "status": "skipped",
                    "message": "AWS Organizations integration is disabled",
                    "tags": tags,
                }

            # Apply tags via Organizations
            from app.services.aws_client import aws_client_service

            org_client = aws_client_service.get_client("organizations")

            # Convert tags to Organizations format
            tag_list = [{"Key": key, "Value": value} for key, value in tags.items()]

            # Tag the account resource
            org_client.tag_resource(
                ResourceId=self.aws_account_id,
                Tags=tag_list,
            )

            logger.info(
                "tags_applied",
                aws_account_id=self.aws_account_id,
                tags=tags,
            )

            # Get current tags to return
            current_tags = aws_organizations_service.list_tags_for_resource(
                self.aws_account_id
            )

            return {
                "status": "success",
                "applied_tags": tags,
                "current_tags": current_tags,
                "message": f"Successfully applied {len(tags)} tag(s) to account",
            }

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            error_message = str(e)

            logger.error(
                "apply_tags_failed",
                aws_account_id=self.aws_account_id,
                error_code=error_code,
                error=error_message,
            )

            return {
                "status": "error",
                "error_code": error_code,
                "error_message": error_message,
                "tags": tags,
            }

        except Exception as e:
            logger.error(
                "apply_tags_failed",
                aws_account_id=self.aws_account_id,
                error=str(e),
            )
            raise