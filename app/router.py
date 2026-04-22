from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Iterable, List, Tuple
import re

from .models import CapabilityMatch
from .registry import CapabilityDefinition, CapabilityRegistry


STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "for", "to", "of", "in", "on", "about", "me",
    "my", "and", "or", "with", "please", "today", "tell", "show", "find", "get", "what", "will",
    "does", "do", "be", "it", "that", "this", "using", "need"
}


@dataclass(frozen=True)
class RequestProfile:
    raw_text: str
    tokens: List[str]
    verbs: List[str]
    entities: List[str]
    wants_comparison: bool
    wants_summary: bool


class SemanticRouter:
    """
    Lightweight metadata-driven router.

    This is intentionally not a brittle phrase-to-tool switch statement.
    It scores requests against capability metadata (description, supports, entities,
    examples, tool descriptions) and returns ranked candidates.
    """

    def __init__(self, registry: CapabilityRegistry) -> None:
        self.registry = registry

    def build_profile(self, text: str) -> RequestProfile:
        raw_tokens = re.findall(r"[a-zA-Z][a-zA-Z\-]+", text.lower())
        tokens = [t for t in raw_tokens if t not in STOPWORDS]
        token_counts = Counter(tokens)
        verbs = [t for t in tokens if t.endswith(("e", "ing", "ize", "ise", "fy")) or t in {"compare", "summarize", "search", "retrieve", "check", "lookup"}]
        entities = re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b", text)
        return RequestProfile(
            raw_text=text,
            tokens=list(token_counts.elements()),
            verbs=verbs,
            entities=entities,
            wants_comparison="compare" in tokens or "warmer" in tokens,
            wants_summary="summarize" in tokens or "summary" in tokens,
        )

    def rank(self, request_text: str) -> List[CapabilityMatch]:
        profile = self.build_profile(request_text)
        ranked: List[Tuple[CapabilityMatch, float]] = []

        for capability in self.registry.capabilities:
            score, reasons = self._score_capability(profile, capability)
            if score > 0:
                ranked.append((CapabilityMatch(capability_id=capability.capability_id, score=round(score, 3), reasons=reasons), score))

        ranked.sort(key=lambda item: item[1], reverse=True)
        return [item[0] for item in ranked]

    def _score_capability(self, profile: RequestProfile, capability: CapabilityDefinition) -> Tuple[float, List[str]]:
        searchable_terms = self._terms_for_capability(capability)
        request_terms = set(profile.tokens)
        overlap = sorted(request_terms.intersection(searchable_terms))
        score = 0.0
        reasons: List[str] = []

        if overlap:
            score += len(overlap) * 1.4
            reasons.append(f"metadata overlap: {', '.join(overlap[:5])}")

        for entity_hint in capability.entities:
            if entity_hint in {"city", "location"} and profile.entities:
                score += 1.25
                reasons.append("named location/entity detected")
                break

        if profile.wants_summary and capability.kind == "retrieval":
            score += 1.2
            reasons.append("retrieval capability fits summarize request")

        if profile.wants_comparison and capability.kind == "lookup":
            score += 0.8
            reasons.append("lookup capability can support comparison")

        if capability.kind in profile.tokens:
            score += 0.6
            reasons.append("request directly mentions capability kind")

        return score, reasons

    @staticmethod
    def _terms_for_capability(capability: CapabilityDefinition) -> set[str]:
        parts: Iterable[str] = [
            capability.description,
            " ".join(capability.supports),
            " ".join(capability.examples),
            " ".join(capability.entities),
            " ".join(tool.description for tool in capability.tools),
        ]
        tokens = set()
        for part in parts:
            tokens.update(re.findall(r"[a-zA-Z][a-zA-Z\-]+", part.lower()))
        return {t for t in tokens if t not in STOPWORDS}
