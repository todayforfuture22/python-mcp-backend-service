from __future__ import annotations

from fastapi import FastAPI

from .executor import RequestExecutor
from .mcp_client import MCPClient
from .models import StructuredResponse, UserRequest
from .planner import RequestPlanner
from .policy import ExecutionPolicy
from .registry import CapabilityRegistry
from .router import SemanticRouter


app = FastAPI(title="MCP Request Processing Service", version="0.1.0")

registry = CapabilityRegistry()
router = SemanticRouter(registry)
planner = RequestPlanner(registry, router)
policy = ExecutionPolicy(registry)
client = MCPClient()
executor = RequestExecutor(registry, client, policy)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/requests", response_model=StructuredResponse)
async def handle_request(payload: UserRequest) -> StructuredResponse:
    plan = planner.create_plan(payload.request)
    if not plan.steps:
        return StructuredResponse(
            status="error",
            data={},
            errors=["No executable plan could be produced for this request."],
            meta={"plan": plan.model_dump()},
        )
    return await executor.execute(payload.request, plan)
