from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from .config import BASE_DIR, load_registry_config


@dataclass(frozen=True)
class ServerDefinition:
    server_id: str
    transport: str
    command: str
    args: List[str]

    @property
    def resolved_args(self) -> List[str]:
        return [str((BASE_DIR / arg).resolve()) if not arg.startswith("/") else arg for arg in self.args]


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    argument_schema: Dict[str, Any]


@dataclass(frozen=True)
class CapabilityDefinition:
    capability_id: str
    server_id: str
    kind: str
    description: str
    supports: List[str]
    examples: List[str]
    entities: List[str]
    max_calls: int
    tools: List[ToolDefinition]


class CapabilityRegistry:
    def __init__(self) -> None:
        cfg = load_registry_config()
        self._servers = {
            server_id: ServerDefinition(server_id=server_id, **definition)
            for server_id, definition in cfg["servers"].items()
        }
        self._capabilities = [
            CapabilityDefinition(
                capability_id=item["id"],
                server_id=item["server_id"],
                kind=item["kind"],
                description=item["description"],
                supports=item["supports"],
                examples=item["examples"],
                entities=item["entities"],
                max_calls=item["max_calls"],
                tools=[ToolDefinition(**tool) for tool in item["tools"]],
            )
            for item in cfg["capabilities"]
        ]
        self._policies = cfg["policies"]

    @property
    def capabilities(self) -> List[CapabilityDefinition]:
        return self._capabilities

    @property
    def policies(self) -> Dict[str, Any]:
        return self._policies

    def get_server(self, server_id: str) -> ServerDefinition:
        return self._servers[server_id]

    def get_capability(self, capability_id: str) -> CapabilityDefinition:
        for capability in self._capabilities:
            if capability.capability_id == capability_id:
                return capability
        raise KeyError(capability_id)
