# MCP Request Processing Service (POC)

A small backend service that accepts a user request, dynamically decides how to fulfill it, invokes one or more MCP-backed capabilities, and returns a structured response.

## What this demonstrates

- **Multiple MCP-backed capabilities**: weather lookup and notes retrieval
- **Dynamic capability selection at runtime** using metadata-driven routing rather than brittle phrase-to-tool mappings
- **Controlled execution boundaries** through allowlisted tools, per-capability call budgets, and max-step limits
- **Simple + complex requests**
  - Simple: single MCP tool call
  - Complex: retrieval from MCP + a second MCP call + local analysis/summarization
- **Extensibility**: new servers/capabilities can be added in `config/capabilities.json` without changing the central request handler

---

## Project structure

```text
mcp_request_poc/
├── app/
│   ├── config.py
│   ├── executor.py
│   ├── main.py
│   ├── mcp_client.py
│   ├── models.py
│   ├── planner.py
│   ├── policy.py
│   ├── registry.py
│   └── router.py
├── config/
│   └── capabilities.json
├── servers/
│   ├── notes_server.py
│   └── weather_server.py
├── tests/
│   └── test_router.py
├── requirements.txt
└── README.md
```

---

## How to run

### 1) Create a virtual environment and install dependencies

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2) Start the API service

From the project root:

```bash
uvicorn app.main:app --reload
```

The service will be available at:

```text
http://127.0.0.1:8000
```

### 3) Send a request

#### Simple request

```bash
curl -X POST http://127.0.0.1:8000/requests \
  -H "Content-Type: application/json" \
  -d '{"request":"Will it rain in London today?"}'
```

#### Complex request

```bash
curl -X POST http://127.0.0.1:8000/requests \
  -H "Content-Type: application/json" \
  -d '{"request":"Find the note about FastAPI auth and summarize whether it mentions JWT"}'
```

---

## Example requests and responses

### Example 1: Simple request

**Request**

```json
{
  "request": "Will it rain in London today?"
}
```

**Response**

```json
{
  "status": "success",
  "data": {
    "plan_strategy": "single_step",
    "results": [
      {
        "content": [],
        "structured": {
          "city": "London",
          "temperature_c": 13,
          "condition": "Cloudy",
          "rain_probability": 65
        }
      }
    ]
  },
  "errors": [],
  "meta": {
    "matches": [
      {
        "capability_id": "weather_lookup",
        "score": 4.05,
        "reasons": [
          "metadata overlap: rain, weather",
          "named location/entity detected"
        ]
      }
    ],
    "trace": []
  }
}
```

### Example 2: Complex request

**Request**

```json
{
  "request": "Find the note about FastAPI auth and summarize whether it mentions JWT"
}
```

**Response**

```json
{
  "status": "success",
  "data": {
    "plan_strategy": "retrieve_then_analyze",
    "summary": "FastAPI auth design: FastAPI auth service uses OAuth2 password flow for login and JWT access tokens for API authorization. Refresh tokens are stored separately and the gateway validates JWT claims before routing.",
    "analysis": {
      "mentions_jwt": true,
      "request": "Find the note about FastAPI auth and summarize whether it mentions JWT"
    }
  },
  "errors": [],
  "meta": {
    "matches": [
      {
        "capability_id": "notes_search",
        "score": 7.0,
        "reasons": [
          "metadata overlap: auth, fastapi, jwt, notes",
          "retrieval capability fits summarize request"
        ]
      }
    ],
    "trace": []
  }
}
```

---

## Design decisions

### 1) Capability registry instead of a giant handler

All MCP-backed capabilities are described in `config/capabilities.json`:

- which server they belong to
- what they support
- which tools are exposed
- what argument shape each tool expects
- how many times they may be called in one request

This avoids hardcoding everything inside the API route.

### 2) Metadata-driven routing instead of brittle phrase checks

The router scores each request against capability metadata:

- capability description
- support terms
- entity hints
- examples
- tool descriptions

This is still lightweight and easy to inspect, but it is more flexible than mapping exact phrases like:

```python
if "weather" in request:
    ...
elif "notes" in request:
    ...
```

New phrasing can still work as long as it is semantically close to the capability metadata.

### 3) Planner/executor split

- **Router** decides which capabilities are relevant
- **Planner** creates an execution plan from the ranked capabilities
- **Policy** validates the plan against safety/boundary rules
- **Executor** performs MCP tool calls and assembles the final response

This keeps responsibilities small and makes each layer easier to test.

### 4) Controlled execution

The service does **not** allow arbitrary tool execution.

It only executes:

- tools present in the capability registry
- tools allowed by the policy allowlist
- tools within a maximum step budget
- tools within each capability's call budget

That enforces clear boundaries and makes the system safer to extend.

---

## Extensibility

### Add a new capability

1. Add a new MCP server under `servers/` (or point to an external one)
2. Register the server in `config/capabilities.json`
3. Add one or more capability entries with metadata and tool definitions
4. Optionally extend the planner with a new reusable planning strategy

No changes are required in the FastAPI endpoint itself.

### Add a new request type

Add a new planning strategy in `planner.py`.

Examples:

- retrieve + compare
- retrieve + transform
- lookup from two capabilities + merge result
- retrieve + validate + summarize

Because the planner operates on ranked capabilities and request shape, the new strategy does not need to be hardcoded to a single literal user phrase.

---

## Assumptions made

- Local/mock MCP servers are acceptable for the POC
- Structured JSON responses are preferred over free-form text
- The notes capability returns a ranked list and the service analyzes the top result
- Local summarization is sufficient for the complex workflow; a third MCP server could be added later for summarization if needed

---

## Tradeoffs and limitations

### Tradeoffs

- The semantic router is intentionally lightweight and transparent; it is **not** a full LLM planner
- The planner currently supports a small number of strategy archetypes to keep the POC understandable
- Local mock data makes the project easy to run, but it is not production-grade integration

### Limitations

- Entity extraction is heuristic-based and simple
- The router uses metadata scoring rather than embeddings or an LLM classifier
- Complex workflows are limited to a few strategy templates
- The notes summarizer is intentionally basic
- Authentication, retries, circuit breaking, caching, and observability are not implemented in this POC

---

## How this maps to the assignment

| Assignment requirement | Where it is addressed |
|---|---|
| Multi-capability support | `config/capabilities.json`, `servers/`, `router.py` |
| Request handling | `app/main.py`, `planner.py`, `executor.py` |
| Controlled execution | `policy.py` |
| Simple + complex requests | `planner.py`, examples above |
| Dynamic capability selection | `router.py` metadata scoring |
| Extensibility | registry + planner/executor separation |
| Structured output | `StructuredResponse` in `models.py` |

---

## Future improvements

- Replace heuristic routing with embeddings or a small classifier
- Support remote MCP transports in addition to local stdio
- Add retries, timeouts, structured logging, and metrics
- Add confidence thresholds and fallback handling
- Add authentication/authorization for external MCP servers
- Move local analysis to a dedicated summarization MCP server
