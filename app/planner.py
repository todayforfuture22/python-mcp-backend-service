from __future__ import annotations

from typing import List
import re

from .models import Plan, ToolInvocation
from .registry import CapabilityRegistry
from .router import SemanticRouter


class RequestPlanner:
    def __init__(self, registry: CapabilityRegistry, router: SemanticRouter) -> None:
        self.registry = registry
        self.router = router

    def create_plan(self, request_text: str) -> Plan:
        matches = self.router.rank(request_text)
        if not matches:
            return Plan(strategy="none", matches=[], steps=[], notes=["No capability matched the request with sufficient confidence."])

        request_lower = request_text.lower()
        notes: List[str] = []

        # Strategy 1: retrieval followed by local summarization/analysis.
        if any(word in request_lower for word in ["summarize", "summary", "mentions", "mention", "contains"]):
            retrieval_match = next((m for m in matches if self.registry.get_capability(m.capability_id).kind == "retrieval"), None)
            if retrieval_match:
                note_query = self._extract_topic(request_text)
                steps = [
                    ToolInvocation(
                        capability_id=retrieval_match.capability_id,
                        server_id=self.registry.get_capability(retrieval_match.capability_id).server_id,
                        tool_name="search_notes",
                        arguments={"query": note_query},
                        rationale="Search the most relevant note before applying local analysis.",
                    )
                ]
                return Plan(strategy="retrieve_then_analyze", matches=matches, steps=steps, notes=notes)

        # Strategy 2: weather comparison if multiple locations are present.
        if "compare" in request_lower or "warmer" in request_lower:
            lookup_match = next((m for m in matches if self.registry.get_capability(m.capability_id).kind == "lookup"), None)
            cities = self._extract_title_case_entities(request_text)
            if lookup_match and len(cities) >= 2:
                steps = [
                    ToolInvocation(
                        capability_id=lookup_match.capability_id,
                        server_id=self.registry.get_capability(lookup_match.capability_id).server_id,
                        tool_name="get_weather",
                        arguments={"city": city},
                        rationale=f"Fetch weather for {city} to support comparison.",
                    )
                    for city in cities[:2]
                ]
                return Plan(strategy="multi_lookup_compare", matches=matches, steps=steps, notes=notes)

        # Strategy 3: single-step direct lookup on best capability.
        best = self.registry.get_capability(matches[0].capability_id)
        if best.capability_id == "weather_lookup":
            city = self._extract_city(request_text)
            steps = [
                ToolInvocation(
                    capability_id=best.capability_id,
                    server_id=best.server_id,
                    tool_name="get_weather",
                    arguments={"city": city},
                    rationale="Direct weather lookup using best-matching capability.",
                )
            ]
        elif best.capability_id == "notes_search":
            topic = self._extract_topic(request_text)
            steps = [
                ToolInvocation(
                    capability_id=best.capability_id,
                    server_id=best.server_id,
                    tool_name="search_notes",
                    arguments={"query": topic},
                    rationale="Direct note search using best-matching capability.",
                )
            ]
        else:
            steps = []

        return Plan(strategy="single_step", matches=matches, steps=steps, notes=notes)

    @staticmethod
    def _extract_city(text: str) -> str:
        entities = RequestPlanner._extract_title_case_entities(text)
        return entities[0] if entities else "London"

    @staticmethod
    def _extract_title_case_entities(text: str) -> List[str]:
        candidates = re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b", text)
        filtered = [item for item in candidates if item.lower() not in {"what", "will", "find", "summarize", "compare"}]
        deduped: List[str] = []
        for item in filtered:
            if item not in deduped:
                deduped.append(item)
        return deduped

    @staticmethod
    def _extract_topic(text: str) -> str:
        quoted = re.findall(r'"([^"]+)"', text)
        if quoted:
            return quoted[0]
        cleaned = re.sub(r"\b(summarize|summary|find|search|for|note|notes|does|mention|mentions|contains|contain|the|about)\b", " ", text, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned or text
