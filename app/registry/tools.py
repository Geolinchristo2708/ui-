# A simple tool registry. Tools are plain functions that nodes can call via engine.call_tool

def detect_smells(code_str: str):
    # very naive: count TODOs and long lines
    issues = 0
    issues += code_str.count("TODO")
    issues += sum(1 for line in code_str.splitlines() if len(line) > 120)
    return {"issues": issues}

def estimate_complexity(function_code: str):
    # naive estimate based on nested keywords
    score = 0
    for kw in ["for", "while", "if", "else", "elif", "try", "except", "with"]:
        score += function_code.count(kw)
    # convert to simple complexity metric
    return {"complexity": max(1, score)}
