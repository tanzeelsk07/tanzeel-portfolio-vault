from __future__ import annotations
import re
from typing import Any, Dict, List


def _matches_type(val: Any, expected: str) -> bool:
    return {
        "object": isinstance(val, dict),
        "array": isinstance(val, list),
        "string": isinstance(val, str),
        "boolean": isinstance(val, bool),
        "integer": isinstance(val, int) and not isinstance(val, bool),
        "number": isinstance(val, (int, float)) and not isinstance(val, bool),
        "null": val is None,
    }.get(expected, True)


def validate(data: Any, schema: Dict[str, Any], path: str = "$") -> List[str]:
    errs: List[str] = []
    if "anyOf" in schema:
        if not any(len(validate(data, sub, path)) == 0 for sub in schema["anyOf"]):
            errs.append(f"{path}: value did not match anyOf branches")
        return errs

    if "const" in schema and data != schema["const"]:
        errs.append(f"{path}: expected const {schema['const']!r}, got {data!r}")

    exp_type = schema.get("type")
    if isinstance(exp_type, list):
        if not any(_matches_type(data, t) for t in exp_type):
            errs.append(f"{path}: expected one of {exp_type}, got {type(data).__name__}")
            return errs
    elif exp_type and not _matches_type(data, exp_type):
        errs.append(f"{path}: expected type '{exp_type}', got '{type(data).__name__}'")
        return errs

    if "enum" in schema and data not in schema["enum"]:
        errs.append(f"{path}: value {data!r} not in enum {schema['enum']}")

    if isinstance(data, (int, float)) and not isinstance(data, bool):
        if "minimum" in schema and data < schema["minimum"]:
            errs.append(f"{path}: {data} < minimum {schema['minimum']}")
        if "maximum" in schema and data > schema["maximum"]:
            errs.append(f"{path}: {data} > maximum {schema['maximum']}")

    if isinstance(data, str):
        if "minLength" in schema and len(data) < schema["minLength"]:
            errs.append(f"{path}: length {len(data)} < minLength {schema['minLength']}")
        if "maxLength" in schema and len(data) > schema["maxLength"]:
            errs.append(f"{path}: length {len(data)} > maxLength {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], data):
            errs.append(f"{path}: string does not match pattern {schema['pattern']!r}")

    if isinstance(data, dict):
        props = schema.get("properties", {})
        for req in schema.get("required", []):
            if req not in data:
                errs.append(f"{path}: missing required key '{req}'")
        if schema.get("additionalProperties") is False:
            for k in data:
                if k not in props:
                    errs.append(f"{path}: unexpected additional property '{k}'")
        for k, sub in props.items():
            if k in data:
                errs.extend(validate(data[k], sub, f"{path}.{k}"))

    if isinstance(data, list):
        if "minItems" in schema and len(data) < schema["minItems"]:
            errs.append(f"{path}: item count {len(data)} < minItems {schema['minItems']}")
        if "maxItems" in schema and len(data) > schema["maxItems"]:
            errs.append(f"{path}: item count {len(data)} > maxItems {schema['maxItems']}")
        if schema.get("uniqueItems") and len({str(x) for x in data}) != len(data):
            errs.append(f"{path}: items must be unique")
        if "items" in schema:
            for i, item in enumerate(data):
                errs.extend(validate(item, schema["items"], f"{path}[{i}]"))
    return errs
