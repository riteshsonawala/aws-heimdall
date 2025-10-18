"""AWS actions framework."""

from app.actions.base import BaseAction, ActionRegistry
from app.actions.list_resources import ListResourcesAction
from app.actions.apply_tags import ApplyTagsAction
from app.actions.get_cost_data import GetCostDataAction

# Register all actions
action_registry = ActionRegistry()
action_registry.register(ListResourcesAction)
action_registry.register(ApplyTagsAction)
action_registry.register(GetCostDataAction)

__all__ = ["BaseAction", "ActionRegistry", "action_registry"]