from ..registry import tools

# Register node functions here so GraphEngine can find them by name
def extract_functions(state, engine):
    ...
def check_complexity(state, engine):
    ...
def detect_issues(state, engine):
    ...
def suggest_improvements(state, engine):
    ...

NODE_FUNCTIONS = {
    "extract_functions": extract_functions,
    "check_complexity": check_complexity,
    "detect_issues": detect_issues,
    "suggest_improvements": suggest_improvements,
    "noop": lambda state, engine: {"next": None}
}

TOOLS = {
    "detect_smells": tools.detect_smells,
    "estimate_complexity": tools.estimate_complexity,
}

# Node implementations
def extract_functions(state: dict, engine):
    """Pretend to extract functions from code text in state['code'].
    We'll split by 'def ' and build a list of function strings.
    """
    code = state.get("code", "")
    funcs = []
    parts = code.split("def ")
    for p in parts[1:]:
        # naive: take until next 'def' or end
        func_body = "def " + p
        funcs.append(func_body)
    state.setdefault("functions", funcs)
    state.setdefault("quality_score", 0)
    return {}

def check_complexity(state: dict, engine):
    funcs = state.get("functions", [])
    complexities = []
    total = 0
    for f in funcs:
        res = engine.call_tool("estimate_complexity", f)
        complexities.append(res["complexity"])
        total += res["complexity"]
    state["complexities"] = complexities
    # lower complexity => higher quality
    state["quality_score"] = max(0, 100 - total * 5)
    return {}

def detect_issues(state: dict, engine):
    funcs = state.get("functions", [])
    issues = 0
    for f in funcs:
        res = engine.call_tool("detect_smells", f)
        issues += res["issues"]
    state["issues"] = issues
    # penalize quality score
    state["quality_score"] = max(0, state.get("quality_score", 0) - issues * 10)
    return {}

def suggest_improvements(state: dict, engine):
    # produce a simple suggestion list and try to bump quality marginally
    suggestions = []
    if state.get("issues", 0) > 0:
        suggestions.append("Address TODOs and long lines")
    for i, c in enumerate(state.get("complexities", [])):
        if c > 4:
            suggestions.append(f"Refactor function #{i} to reduce nesting / complexity")
    state["suggestions"] = suggestions
    # attempt a small improvement
    state["quality_score"] = min(100, state.get("quality_score", 0) + len(suggestions) * 5)
    return {}

# Provide a sample graph spec to create when users want a ready example
SAMPLE_GRAPH = {
    "start": "extract",
    "nodes": {
        "extract": {"fn": "extract_functions", "module_fn": extract_functions},
        "check": {"fn": "check_complexity", "module_fn": check_complexity},
        "detect": {"fn": "detect_issues", "module_fn": detect_issues},
        "suggest": {"fn": "suggest_improvements", "module_fn": suggest_improvements},
        "finish": {"fn": "noop", "module_fn": lambda state, engine: {"next": None}},
    },
    "edges": {
        "extract": "check",
        "check": "detect",
        "detect": [
            {"cond": "state.get('quality_score',0) < 80", "to": "suggest"},
            {"to": "finish"}
        ],
        "suggest": [
            {"cond": "state.get('quality_score',0) >= 80", "to": "finish"},
            {"to": "check"}
        ]
    }
}
