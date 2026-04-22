from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RequestStatus(str, Enum):
    SUCCESS = "success"
    ERROR = "error"


class UserRequest(BaseModel):
    request: str = Field(..., min_length=1)
    context: Dict[str, Any] = Field(default_factory=dict)


class CapabilityMatch(BaseModel):
    capability_id: str
    score: float
    reasons: List[str] = Field(default_factory=list)


class ToolInvocation(BaseModel):
    capability_id: str
    server_id: str
    tool_name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)
    rationale: str


class ExecutionTrace(BaseModel):
    step: int
    invocation: ToolInvocation
    raw_result: Any


class Plan(BaseModel):
    strategy: str
    matches: List[CapabilityMatch]
    steps: List[ToolInvocation]
    notes: List[str] = Field(default_factory=list)


class StructuredResponse(BaseModel):
    status: RequestStatus
    data: Dict[str, Any] = Field(default_factory=dict)
    errors: List[str] = Field(default_factory=list)
    meta: Dict[str, Any] = Field(default_factory=dict)
