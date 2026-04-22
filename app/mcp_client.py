from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, Dict

from .registry import ServerDefinition


class MCPClientError(Exception):
    pass


class MCPClient:
    """
    Thin adapter around the MCP Python SDK.

    This keeps SDK-specific code isolated so the rest of the app can remain clean.
    """

    @asynccontextmanager
    async def session(self, server: ServerDefinition):
        try:
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client
        except Exception as exc:  # pragma: no cover - import path depends on installed SDK
            raise MCPClientError(
                "The `mcp` package is required to run this project. Install dependencies from requirements.txt."
            ) from exc

        params = StdioServerParameters(command=server.command, args=server.resolved_args)

        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                yield session

    async def call_tool(self, server: ServerDefinition, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        async with self.session(server) as session:
            result = await session.call_tool(tool_name, arguments=arguments)
            return self._normalize_result(result)

    @staticmethod
    def _normalize_result(result: Any) -> Dict[str, Any]:
        data: Dict[str, Any] = {"content": [], "structured": None}

        structured = getattr(result, "structuredContent", None)
        if structured is not None:
            data["structured"] = structured

        contents = getattr(result, "content", []) or []
        normalized_content = []
        for item in contents:
            text_value = getattr(item, "text", None)
            if text_value is not None:
                normalized_content.append(text_value)
            else:
                normalized_content.append(str(item))
        data["content"] = normalized_content
        return data
