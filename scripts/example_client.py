#!/usr/bin/env python3
"""
Example Python client for AWS Heimdall API.

Usage:
    python scripts/example_client.py
"""

import os
import requests
from typing import Dict, Any, Optional


class HeimdallClient:
    """Simple client for AWS Heimdall API."""

    def __init__(self, base_url: str, api_key: str):
        """
        Initialize client.

        Args:
            base_url: Base URL of the API (e.g., http://localhost:8000)
            api_key: API key for authentication
        """
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.session = requests.Session()
        self.session.headers.update({"X-API-Key": api_key})

    def health_check(self) -> Dict[str, Any]:
        """Check API health."""
        response = requests.get(f"{self.base_url}/health")
        response.raise_for_status()
        return response.json()

    def list_accounts(
        self,
        page: int = 1,
        page_size: int = 50,
        owner_team: Optional[str] = None,
        environment: Optional[str] = None,
        status: Optional[str] = None,
    ) -> Dict[str, Any]:
        """List accounts with optional filters."""
        params = {"page": page, "page_size": page_size}
        if owner_team:
            params["owner_team"] = owner_team
        if environment:
            params["environment"] = environment
        if status:
            params["status"] = status

        response = self.session.get(f"{self.base_url}/api/v1/accounts/", params=params)
        response.raise_for_status()
        return response.json()

    def create_account(self, account_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new account."""
        response = self.session.post(
            f"{self.base_url}/api/v1/accounts/", json=account_data
        )
        response.raise_for_status()
        return response.json()

    def get_account(self, account_id: int) -> Dict[str, Any]:
        """Get account by ID."""
        response = self.session.get(f"{self.base_url}/api/v1/accounts/{account_id}")
        response.raise_for_status()
        return response.json()

    def get_account_by_aws_id(self, aws_account_id: str) -> Dict[str, Any]:
        """Get account by AWS account ID."""
        response = self.session.get(
            f"{self.base_url}/api/v1/accounts/by-aws-id/{aws_account_id}"
        )
        response.raise_for_status()
        return response.json()

    def update_account(
        self, account_id: int, update_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update an account."""
        response = self.session.put(
            f"{self.base_url}/api/v1/accounts/{account_id}", json=update_data
        )
        response.raise_for_status()
        return response.json()

    def delete_account(self, account_id: int) -> None:
        """Delete an account."""
        response = self.session.delete(f"{self.base_url}/api/v1/accounts/{account_id}")
        response.raise_for_status()

    def list_actions(self) -> Dict[str, Any]:
        """List available AWS actions."""
        response = self.session.get(f"{self.base_url}/api/v1/actions/")
        response.raise_for_status()
        return response.json()

    def execute_action(
        self, aws_account_id: str, action_type: str, parameters: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Execute an AWS action."""
        payload = {"action_type": action_type, "parameters": parameters or {}}
        response = self.session.post(
            f"{self.base_url}/api/v1/actions/{aws_account_id}/execute", json=payload
        )
        response.raise_for_status()
        return response.json()


def main():
    """Example usage of the Heimdall client."""
    # Configuration
    base_url = os.getenv("HEIMDALL_URL", "http://localhost:8000")
    api_key = os.getenv("HEIMDALL_API_KEY", "dev-key-1")

    # Create client
    client = HeimdallClient(base_url, api_key)

    print("AWS Heimdall Client Example")
    print("=" * 60)

    # 1. Check health
    print("\n1. Checking API health...")
    health = client.health_check()
    print(f"   Status: {health['status']}")
    print(f"   Version: {health['version']}")

    # 2. List accounts
    print("\n2. Listing accounts...")
    accounts = client.list_accounts(page_size=10)
    print(f"   Total accounts: {accounts['total']}")
    print(f"   Showing: {len(accounts['accounts'])} accounts")

    # 3. Create a test account
    print("\n3. Creating a test account...")
    try:
        new_account = client.create_account(
            {
                "aws_account_id": "111111111111",
                "account_name": "example-account",
                "owner_team": "platform-team",
                "environment": "dev",
                "status": "active",
                "tags": {"created_by": "example_script"},
                "metadata": {"purpose": "testing"},
            }
        )
        print(f"   Created account ID: {new_account['id']}")
        print(f"   AWS Account ID: {new_account['aws_account_id']}")

        # 4. Update the account
        print("\n4. Updating account...")
        updated = client.update_account(
            new_account["id"], {"status": "suspended", "metadata": {"updated": True}}
        )
        print(f"   Updated status: {updated['status']}")

        # 5. Delete the account
        print("\n5. Deleting test account...")
        client.delete_account(new_account["id"])
        print("   Account deleted successfully")

    except requests.HTTPError as e:
        if e.response.status_code == 409:
            print("   Account already exists (skipping)")
        else:
            raise

    # 6. List available actions
    print("\n6. Listing available AWS actions...")
    actions = client.list_actions()
    print(f"   Available actions: {actions['total']}")
    for action in actions["actions"]:
        print(f"   - {action['action_type']}: {action['description']}")

    print("\n" + "=" * 60)
    print("Example completed!")


if __name__ == "__main__":
    main()