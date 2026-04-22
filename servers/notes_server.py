from __future__ import annotations

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Notes Server", json_response=True)

NOTES = [
    {
        "id": "n1",
        "title": "FastAPI auth design",
        "content": (
            "FastAPI auth service uses OAuth2 password flow for login and JWT access tokens for API authorization. "
            "Refresh tokens are stored separately and the gateway validates JWT claims before routing."
        ),
    },
    {
        "id": "n2",
        "title": "Deployment runbook",
        "content": (
            "Blue-green deployment runbook for the API service. Verify health checks, migrations, and rollback procedure "
            "before switching traffic."
        ),
    },
    {
        "id": "n3",
        "title": "Packing checklist",
        "content": "Umbrella, light jacket, laptop charger, passport copy, medications, and walking shoes.",
    },
]


@mcp.tool()
def search_notes(query: str) -> dict:
    """Search notes by semantic topic or keyword."""
    query_terms = {token.lower() for token in query.split()}
    matches = []
    for note in NOTES:
        haystack = f"{note['title']} {note['content']}".lower()
        score = sum(1 for term in query_terms if term in haystack)
        if score:
            matches.append({"id": note["id"], "title": note["title"], "score": score})
    matches.sort(key=lambda item: item["score"], reverse=True)
    return {"matches": matches}


@mcp.tool()
def get_note(note_id: str) -> str:
    """Get full note contents by note id."""
    for note in NOTES:
        if note["id"] == note_id:
            return f"{note['title']}: {note['content']}"
    return "Note not found"


if __name__ == "__main__":
    mcp.run()
