from fastapi import FastAPI, HTTPException, BackgroundTasks, WebSocket
from pydantic import BaseModel
from uuid import uuid4
import asyncio
from .workflows.code_review import NODE_FUNCTIONS
from .engine.graph import GraphEngine
from .workflows import code_review

app = FastAPI(title="Minimal Workflow Engine")

# In-memory stores
GRAPHS = {}
RUNS = {}
ENGINE = GraphEngine(tool_registry={**code_review.TOOLS, **code_review.NODE_FUNCTIONS})



class CreateGraphRequest(BaseModel):
    graph: dict


class RunGraphRequest(BaseModel):
    graph_id: str
    initial_state: dict = {}


@app.post("/graph/create")
async def create_graph(req: CreateGraphRequest):
    graph_id = str(uuid4())
    GRAPHS[graph_id] = req.graph
    return {"graph_id": graph_id}


@app.post("/graph/run")
async def run_graph(req: RunGraphRequest, background_tasks: BackgroundTasks):
    graph = GRAPHS.get(req.graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found")

    run_id = str(uuid4())
    RUNS[run_id] = {
        "state": req.initial_state.copy(),
        "logs": [],
        "status": "running",
    }

    # run in background
    background_tasks.add_task(ENGINE.run_graph, graph, RUNS[run_id]["state"], RUNS[run_id]["logs"], run_id, RUNS)

    return {"run_id": run_id}


@app.get("/graph/state/{run_id}")
async def get_state(run_id: str):
    run = RUNS.get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return {"state": run["state"], "logs": run["logs"], "status": run["status"]}


# Optional: simple WebSocket to stream logs for a run
@app.websocket("/ws/run/{run_id}")
async def websocket_run_logs(websocket: WebSocket, run_id: str):
    await websocket.accept()
    last_len = 0
    try:
        while True:
            run = RUNS.get(run_id)
            if not run:
                await websocket.send_json({"error": "run_not_found"})
                break
            logs = run["logs"]
            if len(logs) > last_len:
                # send new logs
                for entry in logs[last_len:]:
                    await websocket.send_json({"log": entry})
                last_len = len(logs)
            if run["status"] != "running":
                await websocket.send_json({"status": run["status"]})
                break
            await asyncio.sleep(0.5)
    except Exception:
        await websocket.close()
