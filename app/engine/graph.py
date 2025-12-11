import asyncio
from typing import Callable, Dict, Any, List

SAFE_EVAL_GLOBALS = {"__builtins__": {}}

class GraphEngine:
    def __init__(self, tool_registry: Dict[str, Callable] = None):
        self.tools = tool_registry or {}

    def call_tool(self, tool_name: str, *args, **kwargs):
        tool = self.tools.get(tool_name)
        if not tool:
            raise RuntimeError(f"Tool {tool_name} not found")
        return tool(*args, **kwargs)

    async def run_graph(self, graph: dict, state: dict, logs: list, run_id: str = None, runs_store: dict = None):
        """Execute a graph specification.

        Graph format (example):
        {
          "start": "extract",
          "nodes": {
             "extract": {"fn": "extract_functions"},
             "check": {"fn": "check_complexity"},
             ...
          },
          "edges": {
             "extract": "check",
             "check": [
                {"cond": "state['quality_score'] < 80", "to": "suggest"},
                {"to": "finish"}
             ]
          }
        }
        """
        logs.append(f"run {run_id} started")
        start = graph.get("start")
        nodes = graph.get("nodes", {})
        edges = graph.get("edges", {})

        current = start
        step_count = 0
        try:
            while current:
                step_count += 1
                if step_count > 1000:
                    logs.append("max steps exceeded, stopping to prevent infinite loop")
                    break
                node_spec = nodes.get(current)
                if not node_spec:
                    logs.append(f"node {current} not found, stopping")
                    break

                fn_name = node_spec.get("fn")
                # Find callable: nodes are referenced by name in workflows module
                fn = None
                # try to use provided module_fn first
                if "module_fn" in node_spec:
                    fn = node_spec["module_fn"]
                else:
                    # fallback: function name in tools / registry
                    fn = self.tools.get(fn_name)

                if not fn or not callable(fn):
                    logs.append(f"function for node {current} not found: {fn_name}")
                    break

                logs.append(f"running node: {current}")
                # support async and sync functions
                if asyncio.iscoroutinefunction(fn):
                    result = await fn(state, self)
                else:
                    # run sync function in threadpool
                    loop = asyncio.get_event_loop()
                    result = await loop.run_in_executor(None, lambda: fn(state, self))

                # result may update state or provide routing info
                # allow node to return {'next': 'node_name'} to override edges
                next_node = None
                if isinstance(result, dict) and result.get("next"):
                    next_node = result.get("next")

                if not next_node:
                    # compute next from edges
                    edge = edges.get(current)
                    if not edge:
                        # default: stop
                        logs.append(f"no edge from {current}, stopping")
                        break
                    # edge may be str or list
                    if isinstance(edge, str):
                        next_node = edge
                    elif isinstance(edge, list):
                        # evaluate branches sequentially; first matching cond wins
                        matched = False
                        for br in edge:
                            cond = br.get("cond")
                            target = br.get("to")
                            if cond:
                                try:
                                    # safe-ish eval using state only
                                    cond_result = eval(cond, SAFE_EVAL_GLOBALS, {"state": state})
                                except Exception as e:
                                    logs.append(f"cond eval error on {current}: {e}")
                                    cond_result = False
                                if cond_result:
                                    next_node = target
                                    matched = True
                                    break
                            else:
                                # default branch
                                next_node = target
                                matched = True
                                break
                        if not matched and next_node is None:
                            # nothing matched -> stop
                            logs.append(f"no branch matched from {current}, stopping")
                            break
                    else:
                        logs.append(f"invalid edge type for {current}, stopping")
                        break

                # update store periodically if provided
                if runs_store is not None and run_id:
                    runs_store[run_id]["state"] = state
                    runs_store[run_id]["logs"] = logs

                # proceed
                current = next_node
                # small delay to simulate async and allow logs to be streamed
                await asyncio.sleep(0.01)

            logs.append("run finished")
            if runs_store is not None and run_id:
                runs_store[run_id]["status"] = "finished"
        except Exception as e:
            logs.append(f"run error: {e}")
            if runs_store is not None and run_id:
                runs_store[run_id]["status"] = "error"
