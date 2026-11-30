"""Strict, versioned metadata contracts shared by external offline runners."""

import hashlib
import json

from auditor_tools.contracts import identifier, mapping, number, sequence


def object_schema(value: object, schema: str, keys: set[str]) -> dict:
    result = mapping(value, schema)
    if result.get("schema") != schema:
        raise ValueError(f"expected {schema}")
    extra = set(result) - keys - {"schema"}
    if extra:
        raise ValueError(f"{schema}: unsupported fields: {sorted(extra)}")
    return result


def choice(value: object, allowed: set[str], label: str) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(f"{label} must be one of {sorted(allowed)}")
    return value


def boolean(value: object, label: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{label} must be boolean")
    return value


def ids(value: object, label: str) -> list[str]:
    result = [identifier(item, label) for item in sequence(value, label)]
    if len(set(result)) != len(result):
        raise ValueError(f"{label} contains duplicates")
    return result


def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()


def optional_number(value: object, label: str) -> float | None:
    return None if value is None else number(value, label)
