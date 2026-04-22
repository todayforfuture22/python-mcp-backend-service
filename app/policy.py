from __future__ import annotations

from .models import Plan
from .registry import CapabilityRegistry


class PolicyError(Exception):
    pass


class ExecutionPolicy:
    def __init__(self, registry: CapabilityRegistry) -> None:
        self.registry = registry

    def validate(self, plan: Plan) -> None:
        max_steps = self.registry.policies["default_max_steps"]
        if len(plan.steps) > max_steps:
            raise PolicyError(f"Plan exceeds maximum of {max_steps} tool calls.")

        allowlisted = self.registry.policies["allowlisted_tools"]
        per_capability_counts: dict[str, int] = {}

        for step in plan.steps:
            server_tools = allowlisted.get(step.server_id, [])
            if step.tool_name not in server_tools:
                raise PolicyError(f"Tool {step.tool_name} is not allowed for server {step.server_id}.")

            per_capability_counts[step.capability_id] = per_capability_counts.get(step.capability_id, 0) + 1
            capability = self.registry.get_capability(step.capability_id)
            if per_capability_counts[step.capability_id] > capability.max_calls:
                raise PolicyError(f"Capability {step.capability_id} exceeded max call budget of {capability.max_calls}.")
