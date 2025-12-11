# Minimal Workflow Engine (AI Engineering assignment)

This project implements a small workflow/graph engine using FastAPI. It supports:

- Nodes as Python callables that read/modify shared `state`.
- A simple tool registry nodes can call.
- Edges with conditional branching and looping (via edges pointing back).
- FastAPI endpoints to create graphs and run them. Runs are stored in-memory.
- A sample Code Review workflow (rule-based).

## Install

```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload
```

## Endpoints

- `POST /graph/create` - body `{ "graph": <graph-spec> }` → returns `{ "graph_id": "..." }`
- `POST /graph/run` - body `{ "graph_id": "...", "initial_state": {"code": "..." } }` → returns `{ "run_id": "..." }`
- `GET /graph/state/{run_id}` - returns run `state`, `logs`, and `status`.
- `ws /ws/run/{run_id}` - optional websocket to stream logs.

## Example (curl)

1. Create the sample graph (use the SAMPLE_GRAPH from `app.workflows.code_review` or POST the JSON yourself)

```bash
curl -X POST "http://127.0.0.1:8000/graph/create" -H "Content-Type: application/json" -d '{ "graph": <SAMPLE_GRAPH_JSON> }'
```

2. Run the graph:

```bash
curl -X POST "http://127.0.0.1:8000/graph/run" -H "Content-Type: application/json" -d '{ "graph_id": "<id>", "initial_state": {"code": "def a():\n    pass\n# TODO: fix"} }'
```

3. Poll state:

```bash
curl http://127.0.0.1:8000/graph/state/<run_id>
```

## What to improve (if given more time)

- Add persistent storage (SQLite)
- Add richer node definitions, typed inputs/outputs
- Improve condition evaluation (secure expression language)
- Add authentication + API docs for user graphs
- Add tests and CI
