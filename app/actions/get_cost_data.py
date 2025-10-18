"""Action to get cost and usage data for an AWS account."""

from typing import Dict, Any
from datetime import datetime, timedelta

from botocore.exceptions import ClientError

from app.actions.base import BaseAction
from app.services.aws_client import aws_client_service
from app.core.logging import get_logger

logger = get_logger(__name__)


class GetCostDataAction(BaseAction):
    """Get cost and usage data for an AWS account."""

    action_type = "get_cost_data"
    description = "Get cost and usage data for an AWS account"

    def validate_parameters(self) -> None:
        """Validate action parameters."""
        # Default to last 30 days if not specified
        if "start_date" not in self.parameters:
            self.parameters["start_date"] = (
                datetime.utcnow() - timedelta(days=30)
            ).strftime("%Y-%m-%d")

        if "end_date" not in self.parameters:
            self.parameters["end_date"] = datetime.utcnow().strftime("%Y-%m-%d")

        # Validate date format
        try:
            datetime.strptime(self.parameters["start_date"], "%Y-%m-%d")
            datetime.strptime(self.parameters["end_date"], "%Y-%m-%d")
        except ValueError:
            raise ValueError("Dates must be in YYYY-MM-DD format")

    async def execute(self) -> Dict[str, Any]:
        """
        Execute the get cost data action.

        Returns:
            Dictionary containing cost and usage data
        """
        start_date = self.parameters["start_date"]
        end_date = self.parameters["end_date"]
        granularity = self.parameters.get("granularity", "MONTHLY")
        metrics = self.parameters.get("metrics", ["UnblendedCost"])

        try:
            # Get Cost Explorer client
            # Note: Cost Explorer doesn't support cross-account role assumption
            # You need to call this from the management account or the account itself
            ce_client = aws_client_service.get_cross_account_client(
                "ce", self.aws_account_id
            )

            # Get cost and usage
            response = ce_client.get_cost_and_usage(
                TimePeriod={
                    "Start": start_date,
                    "End": end_date,
                },
                Granularity=granularity,
                Metrics=metrics,
                Filter={
                    "Dimensions": {
                        "Key": "LINKED_ACCOUNT",
                        "Values": [self.aws_account_id],
                    }
                },
                GroupBy=[
                    {
                        "Type": "DIMENSION",
                        "Key": "SERVICE",
                    }
                ],
            )

            # Process results
            results_by_time = []
            total_cost = 0.0

            for result in response.get("ResultsByTime", []):
                time_period = result["TimePeriod"]
                groups = result.get("Groups", [])

                period_data = {
                    "start_date": time_period["Start"],
                    "end_date": time_period["End"],
                    "services": [],
                    "total": 0.0,
                }

                for group in groups:
                    service = group["Keys"][0]
                    amount = float(group["Metrics"]["UnblendedCost"]["Amount"])
                    currency = group["Metrics"]["UnblendedCost"]["Unit"]

                    period_data["services"].append({
                        "service": service,
                        "cost": amount,
                        "currency": currency,
                    })
                    period_data["total"] += amount

                total_cost += period_data["total"]
                results_by_time.append(period_data)

            logger.info(
                "cost_data_retrieved",
                aws_account_id=self.aws_account_id,
                start_date=start_date,
                end_date=end_date,
                total_cost=total_cost,
            )

            return {
                "status": "success",
                "aws_account_id": self.aws_account_id,
                "time_period": {
                    "start": start_date,
                    "end": end_date,
                },
                "granularity": granularity,
                "total_cost": round(total_cost, 2),
                "currency": "USD",
                "results_by_time": results_by_time,
            }

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            error_message = str(e)

            logger.error(
                "get_cost_data_failed",
                aws_account_id=self.aws_account_id,
                error_code=error_code,
                error=error_message,
            )

            # Cost Explorer might not be available or enabled
            if error_code in ["AccessDeniedException", "UnauthorizedException"]:
                return {
                    "status": "error",
                    "error_code": error_code,
                    "message": "Cost Explorer access denied. Ensure it's enabled and you have permissions.",
                    "aws_account_id": self.aws_account_id,
                }

            return {
                "status": "error",
                "error_code": error_code,
                "error_message": error_message,
                "aws_account_id": self.aws_account_id,
            }

        except Exception as e:
            logger.error(
                "get_cost_data_failed",
                aws_account_id=self.aws_account_id,
                error=str(e),
            )
            raise