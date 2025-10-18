"""Base action class for AWS operations."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Type

from app.core.logging import get_logger

logger = get_logger(__name__)


class BaseAction(ABC):
    """Base class for all AWS actions."""

    # Action type identifier (must be unique)
    action_type: str = ""

    # Action description
    description: str = ""

    def __init__(self, aws_account_id: str, parameters: Optional[Dict[str, Any]] = None):
        """
        Initialize action.

        Args:
            aws_account_id: Target AWS account ID
            parameters: Action-specific parameters
        """
        self.aws_account_id = aws_account_id
        self.parameters = parameters or {}

    @abstractmethod
    async def execute(self) -> Dict[str, Any]:
        """
        Execute the action.

        Returns:
            Action result dictionary

        Raises:
            Exception: If action execution fails
        """
        pass

    def validate_parameters(self) -> None:
        """
        Validate action parameters.

        Raises:
            ValueError: If parameters are invalid
        """
        pass

    async def run(self) -> Dict[str, Any]:
        """
        Run the action with validation.

        Returns:
            Action result dictionary
        """
        logger.info(
            "action_starting",
            action_type=self.action_type,
            aws_account_id=self.aws_account_id,
        )

        # Validate parameters
        self.validate_parameters()

        # Execute action
        result = await self.execute()

        logger.info(
            "action_completed",
            action_type=self.action_type,
            aws_account_id=self.aws_account_id,
        )

        return result


class ActionRegistry:
    """Registry for managing available actions."""

    def __init__(self):
        """Initialize action registry."""
        self._actions: Dict[str, Type[BaseAction]] = {}

    def register(self, action_class: Type[BaseAction]) -> None:
        """
        Register an action.

        Args:
            action_class: Action class to register

        Raises:
            ValueError: If action type is already registered
        """
        action_type = action_class.action_type
        if not action_type:
            raise ValueError(f"Action class {action_class.__name__} must define action_type")

        if action_type in self._actions:
            raise ValueError(f"Action type '{action_type}' is already registered")

        self._actions[action_type] = action_class
        logger.info("action_registered", action_type=action_type)

    def get(self, action_type: str) -> Optional[Type[BaseAction]]:
        """
        Get action class by type.

        Args:
            action_type: Action type identifier

        Returns:
            Action class or None if not found
        """
        return self._actions.get(action_type)

    def list_actions(self) -> Dict[str, str]:
        """
        List all registered actions.

        Returns:
            Dictionary mapping action types to descriptions
        """
        return {
            action_type: action_class.description
            for action_type, action_class in self._actions.items()
        }

    def create_action(
        self,
        action_type: str,
        aws_account_id: str,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> BaseAction:
        """
        Create an action instance.

        Args:
            action_type: Action type identifier
            aws_account_id: Target AWS account ID
            parameters: Action-specific parameters

        Returns:
            Action instance

        Raises:
            ValueError: If action type is not registered
        """
        action_class = self.get(action_type)
        if not action_class:
            raise ValueError(f"Unknown action type: {action_type}")

        return action_class(aws_account_id=aws_account_id, parameters=parameters)