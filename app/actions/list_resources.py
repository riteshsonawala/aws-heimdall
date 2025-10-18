"""Action to list AWS resources in an account."""

from typing import Dict, Any

from botocore.exceptions import ClientError

from app.actions.base import BaseAction
from app.services.aws_client import aws_client_service
from app.core.logging import get_logger

logger = get_logger(__name__)


class ListResourcesAction(BaseAction):
    """List AWS resources in an account (EC2, S3, RDS)."""

    action_type = "list_resources"
    description = "List all resources in an AWS account (EC2 instances, S3 buckets, RDS instances)"

    async def execute(self) -> Dict[str, Any]:
        """
        Execute the list resources action.

        Returns:
            Dictionary containing resource counts and summaries
        """
        result = {
            "ec2_instances": [],
            "s3_buckets": [],
            "rds_instances": [],
            "summary": {},
        }

        try:
            # List EC2 instances
            result["ec2_instances"] = await self._list_ec2_instances()

            # List S3 buckets
            result["s3_buckets"] = await self._list_s3_buckets()

            # List RDS instances
            result["rds_instances"] = await self._list_rds_instances()

            # Generate summary
            result["summary"] = {
                "ec2_instance_count": len(result["ec2_instances"]),
                "s3_bucket_count": len(result["s3_buckets"]),
                "rds_instance_count": len(result["rds_instances"]),
                "total_resources": (
                    len(result["ec2_instances"])
                    + len(result["s3_buckets"])
                    + len(result["rds_instances"])
                ),
            }

            logger.info(
                "resources_listed",
                aws_account_id=self.aws_account_id,
                summary=result["summary"],
            )

            return result

        except Exception as e:
            logger.error(
                "list_resources_failed",
                aws_account_id=self.aws_account_id,
                error=str(e),
            )
            raise

    async def _list_ec2_instances(self) -> list:
        """List EC2 instances."""
        try:
            ec2_client = aws_client_service.get_cross_account_client(
                "ec2", self.aws_account_id
            )

            response = ec2_client.describe_instances()
            instances = []

            for reservation in response.get("Reservations", []):
                for instance in reservation.get("Instances", []):
                    instances.append({
                        "instance_id": instance["InstanceId"],
                        "instance_type": instance["InstanceType"],
                        "state": instance["State"]["Name"],
                        "launch_time": instance["LaunchTime"].isoformat(),
                        "availability_zone": instance["Placement"]["AvailabilityZone"],
                        "tags": {
                            tag["Key"]: tag["Value"]
                            for tag in instance.get("Tags", [])
                        },
                    })

            return instances

        except ClientError as e:
            logger.warning(
                "ec2_list_failed",
                aws_account_id=self.aws_account_id,
                error=str(e),
            )
            return []

    async def _list_s3_buckets(self) -> list:
        """List S3 buckets."""
        try:
            s3_client = aws_client_service.get_cross_account_client(
                "s3", self.aws_account_id
            )

            response = s3_client.list_buckets()
            buckets = []

            for bucket in response.get("Buckets", []):
                bucket_info = {
                    "name": bucket["Name"],
                    "creation_date": bucket["CreationDate"].isoformat(),
                }

                # Try to get bucket region
                try:
                    location_response = s3_client.get_bucket_location(
                        Bucket=bucket["Name"]
                    )
                    bucket_info["region"] = location_response.get(
                        "LocationConstraint"
                    ) or "us-east-1"
                except ClientError:
                    bucket_info["region"] = "unknown"

                buckets.append(bucket_info)

            return buckets

        except ClientError as e:
            logger.warning(
                "s3_list_failed",
                aws_account_id=self.aws_account_id,
                error=str(e),
            )
            return []

    async def _list_rds_instances(self) -> list:
        """List RDS instances."""
        try:
            rds_client = aws_client_service.get_cross_account_client(
                "rds", self.aws_account_id
            )

            response = rds_client.describe_db_instances()
            instances = []

            for instance in response.get("DBInstances", []):
                instances.append({
                    "db_instance_identifier": instance["DBInstanceIdentifier"],
                    "db_instance_class": instance["DBInstanceClass"],
                    "engine": instance["Engine"],
                    "engine_version": instance["EngineVersion"],
                    "status": instance["DBInstanceStatus"],
                    "availability_zone": instance.get("AvailabilityZone"),
                    "allocated_storage": instance.get("AllocatedStorage"),
                })

            return instances

        except ClientError as e:
            logger.warning(
                "rds_list_failed",
                aws_account_id=self.aws_account_id,
                error=str(e),
            )
            return []