from __future__ import annotations

from typing import Any, Dict, List

from .mcp_client import MCPClient
from .models import ExecutionTrace, Plan, StructuredResponse
from .policy import ExecutionPolicy, PolicyError
from .registry import CapabilityRegistry


class RequestExecutor:
    def __init__(self, registry: CapabilityRegistry, client: MCPClient, policy: ExecutionPolicy) -> None:
        self.registry = registry
        self.client = client
        self.policy = policy

    async def execute(self, request_text: str, plan: Plan) -> StructuredResponse:
        try:
            self.policy.validate(plan)
        except PolicyError as exc:
            return StructuredResponse(status="error", data={}, errors=[str(exc)], meta={"plan": plan.model_dump()})

        traces: List[ExecutionTrace] = []

        for idx, step in enumerate(plan.steps, start=1):
            server = self.registry.get_server(step.server_id)
            result = await self.client.call_tool(server, step.tool_name, step.arguments)
            traces.append(ExecutionTrace(step=idx, invocation=step, raw_result=result))

            if plan.strategy == "retrieve_then_analyze" and step.tool_name == "search_notes":
                note_id = self._pick_first_note_id(result)
                if note_id:
                    note_result = await self.client.call_tool(server, "get_note", {"note_id": note_id})
                    traces.append(
                        ExecutionTrace(
                            step=idx + 1,
                            invocation=step.model_copy(update={"tool_name": "get_note", "arguments": {"note_id": note_id}, "rationale": "Fetch best note for local analysis."}),
                            raw_result=note_result,
                        )
                    )
                    return self._finalize_analysis_response(request_text, plan, traces, note_result)

        return self._finalize_standard_response(plan, traces)

    @staticmethod
    def _pick_first_note_id(result: Dict[str, Any]) -> str | None:
        structured = result.get("structured") or {}
        matches = structured.get("matches") if isinstance(structured, dict) else None
        if matches:
            return matches[0].get("id")
        return None

    def _finalize_standard_response(self, plan: Plan, traces: List[ExecutionTrace]) -> StructuredResponse:
        return StructuredResponse(
            status="success",
            data={
                "plan_strategy": plan.strategy,
                "results": [trace.raw_result for trace in traces],
            },
            errors=[],
            meta={
                "matches": [match.model_dump() for match in plan.matches],
                "trace": [trace.model_dump() for trace in traces],
            },
        )

    def _finalize_analysis_response(self, request_text: str, plan: Plan, traces: List[ExecutionTrace], note_result: Dict[str, Any]) -> StructuredResponse:
        note_text = "\n".join(note_result.get("content", []))
        mentions_jwt = "jwt" in note_text.lower()
        summary = self._summarize_text(note_text)
        return StructuredResponse(
            status="success",
            data={
                "plan_strategy": plan.strategy,
                "summary": summary,
                "analysis": {
                    "mentions_jwt": mentions_jwt,
                    "request": request_text,
                },
            },
            errors=[],
            meta={
                "matches": [match.model_dump() for match in plan.matches],
                "trace": [trace.model_dump() for trace in traces],
            },
        )

    @staticmethod
    def _summarize_text(text: str) -> str:
        sentences = [segment.strip() for segment in text.replace("\n", " ").split(".") if segment.strip()]
        return ". ".join(sentences[:2]) + ("." if sentences else "")
