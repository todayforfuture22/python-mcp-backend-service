from app.planner import RequestPlanner
from app.registry import CapabilityRegistry
from app.router import SemanticRouter


def test_weather_request_routes_to_weather_capability():
    registry = CapabilityRegistry()
    router = SemanticRouter(registry)
    matches = router.rank("Will it rain in London today?")
    assert matches
    assert matches[0].capability_id == "weather_lookup"


def test_note_request_creates_retrieval_plan():
    registry = CapabilityRegistry()
    router = SemanticRouter(registry)
    planner = RequestPlanner(registry, router)
    plan = planner.create_plan('Find the note about "FastAPI auth" and summarize whether it mentions JWT')
    assert plan.strategy == "retrieve_then_analyze"
    assert plan.steps[0].tool_name == "search_notes"
