"""JSON Schema Draft 2020-12 subset validator supporting $ref, $defs, oneOf/anyOf/allOf/not, if/then/else, and formats."""

from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Any

from .refs import dereference

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
_URI_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://\S+$")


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


def _check_format(val: str, fmt: str) -> bool:
    if fmt == "email":
        return bool(_EMAIL_RE.match(val))
    if fmt == "uuid":
        return bool(_UUID_RE.match(val))
    if fmt == "uri":
        return bool(_URI_RE.match(val))
    if fmt == "date":
        try:
            datetime.strptime(val, "%Y-%m-%d")
            return True
        except ValueError:
            return False
    if fmt == "date-time":
        try:
            datetime.fromisoformat(val.replace("Z", "+00:00"))
            return True
        except ValueError:
            return False
    return True


def validate(
    data: Any,
    schema: dict[str, Any],
    path: str = "$",
    *,
    root_schema: dict[str, Any] | None = None,
) -> list[str]:
    """Validate ``data`` against a JSON Schema Draft 2020-12 subset."""
    root = root_schema if root_schema is not None else schema
    sch = dereference(schema, root)
    errs: list[str] = []

    if "allOf" in sch:
        for branch in sch["allOf"]:
            errs.extend(validate(data, branch, path, root_schema=root))

    if "anyOf" in sch:
        if not any(len(validate(data, sub, path, root_schema=root)) == 0 for sub in sch["anyOf"]):
            errs.append(f"{path}: value did not match anyOf branches")
        if "type" not in sch and "properties" not in sch:
            return errs

    if "oneOf" in sch:
        matches = sum(1 for sub in sch["oneOf"] if len(validate(data, sub, path, root_schema=root)) == 0)
        if matches != 1:
            errs.append(f"{path}: value matched {matches} oneOf branches (expected exactly 1)")
        if "type" not in sch and "properties" not in sch:
            return errs

    if "not" in sch and len(validate(data, sch["not"], path, root_schema=root)) == 0:
        errs.append(f"{path}: value must not match 'not' subschema")

    if "if" in sch:
        if_ok = len(validate(data, sch["if"], path, root_schema=root)) == 0
        if if_ok and "then" in sch:
            errs.extend(validate(data, sch["then"], path, root_schema=root))
        elif not if_ok and "else" in sch:
            errs.extend(validate(data, sch["else"], path, root_schema=root))

    if "const" in sch and data != sch["const"]:
        errs.append(f"{path}: expected const {sch['const']!r}, got {data!r}")

    exp_type = sch.get("type")
    if isinstance(exp_type, list):
        if not any(_matches_type(data, t) for t in exp_type):
            errs.append(f"{path}: expected one of {exp_type}, got {type(data).__name__}")
            return errs
    elif isinstance(exp_type, str) and not _matches_type(data, exp_type):
        errs.append(f"{path}: expected type '{exp_type}', got '{type(data).__name__}'")
        return errs

    if "enum" in sch and data not in sch["enum"]:
        errs.append(f"{path}: value {data!r} not in enum {sch['enum']}")

    if isinstance(data, (int, float)) and not isinstance(data, bool):
        if not math.isfinite(data):
            errs.append(f"{path}: number must be finite")
        else:
            if "minimum" in sch and data < sch["minimum"]:
                errs.append(f"{path}: {data} < minimum {sch['minimum']}")
            if "maximum" in sch and data > sch["maximum"]:
                errs.append(f"{path}: {data} > maximum {sch['maximum']}")
            if "exclusiveMinimum" in sch and data <= sch["exclusiveMinimum"]:
                errs.append(f"{path}: {data} <= exclusiveMinimum {sch['exclusiveMinimum']}")
            if "exclusiveMaximum" in sch and data >= sch["exclusiveMaximum"]:
                errs.append(f"{path}: {data} >= exclusiveMaximum {sch['exclusiveMaximum']}")
            if "multipleOf" in sch and sch["multipleOf"] > 0:
                rem = abs((data / sch["multipleOf"]) - round(data / sch["multipleOf"]))
                if rem > 1e-9:
                    errs.append(f"{path}: {data} is not a multipleOf {sch['multipleOf']}")

    if isinstance(data, str):
        if "minLength" in sch and len(data) < sch["minLength"]:
            errs.append(f"{path}: length {len(data)} < minLength {sch['minLength']}")
        if "maxLength" in sch and len(data) > sch["maxLength"]:
            errs.append(f"{path}: length {len(data)} > maxLength {sch['maxLength']}")
        if "pattern" in sch and not re.search(sch["pattern"], data):
            errs.append(f"{path}: string does not match pattern {sch['pattern']!r}")
        if "format" in sch and not _check_format(data, str(sch["format"])):
            errs.append(f"{path}: string does not match format {sch['format']!r}")

    if isinstance(data, dict):
        props = sch.get("properties", {})
        pat_props = sch.get("patternProperties", {})
        if "minProperties" in sch and len(data) < sch["minProperties"]:
            errs.append(f"{path}: property count {len(data)} < minProperties {sch['minProperties']}")
        if "maxProperties" in sch and len(data) > sch["maxProperties"]:
            errs.append(f"{path}: property count {len(data)} > maxProperties {sch['maxProperties']}")
        for req in sch.get("required", []):
            if req not in data:
                errs.append(f"{path}: missing required key '{req}'")
        for k, v in data.items():
            matched_prop = k in props
            if matched_prop:
                errs.extend(validate(v, props[k], f"{path}.{k}", root_schema=root))
            matched_pat = False
            for pat, psub in pat_props.items():
                if re.search(pat, k):
                    matched_pat = True
                    errs.extend(validate(v, psub, f"{path}.{k}", root_schema=root))
            if not matched_prop and not matched_pat:
                ap = sch.get("additionalProperties", True)
                if ap is False:
                    errs.append(f"{path}: unexpected additional property '{k}'")
                elif isinstance(ap, dict):
                    errs.extend(validate(v, ap, f"{path}.{k}", root_schema=root))

    if isinstance(data, list):
        if "minItems" in sch and len(data) < sch["minItems"]:
            errs.append(f"{path}: item count {len(data)} < minItems {sch['minItems']}")
        if "maxItems" in sch and len(data) > sch["maxItems"]:
            errs.append(f"{path}: item count {len(data)} > maxItems {sch['maxItems']}")
        if sch.get("uniqueItems") and len({str(x) for x in data}) != len(data):
            errs.append(f"{path}: items must be unique")
        if "prefixItems" in sch:
            for i, psub in enumerate(sch["prefixItems"]):
                if i < len(data):
                    errs.extend(validate(data[i], psub, f"{path}[{i}]", root_schema=root))
        if "items" in sch and isinstance(sch["items"], dict):
            start_i = len(sch.get("prefixItems", []))
            for i in range(start_i, len(data)):
                errs.extend(validate(data[i], sch["items"], f"{path}[{i}]", root_schema=root))
        if "contains" in sch and not any(len(validate(item, sch["contains"], f"{path}[{i}]", root_schema=root)) == 0 for i, item in enumerate(data)):
            errs.append(f"{path}: array contains no element matching 'contains'")
    return errs
