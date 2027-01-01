import json

REQUIRED = {"tool": str, "severity": str, "line": int, "fix": str}

def validate_payload(raw: str) -> dict:
    data = json.loads(raw)
    errors = []
    for k, expected_type in REQUIRED.items():
        if k not in data:
            errors.append(f"Missing required key: {k}")
        elif not isinstance(data[k], expected_type):
            errors.append(f"Key '{k}' expected {expected_type.__name__}")
    return {"valid": len(errors) == 0, "errors": errors, "data": data}
