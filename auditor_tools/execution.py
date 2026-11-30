"""Explicit execution metadata only; names and timing never establish identity."""

from auditor_tools.contracts import identifier, integer, mapping, sequence
from auditor_tools.evidence import boolean, choice, ids, object_schema
from auditor_tools.otlp import normalize_otlp


RETRY_REASONS = {"timeout", "rate_limit", "transient", "validation", "fallback", "other"}
ID_FIELDS = {"run_id", "layer", "attempt_id", "logical_call_id", "model_version",
             "clock_domain", "parent_attempt_id"}
TIME_FIELDS = {"start_ns", "end_ns", "deadline_ns", "cancel_ns"}
USAGE_FIELDS = {"input_tokens", "output_tokens", "cache_read_tokens",
                "cache_write_tokens", "reasoning_tokens"}
RECORD_FIELDS = ID_FIELDS | TIME_FIELDS | USAGE_FIELDS | {
    "retry_reason", "depends_on", "status", "evidence_ref",
}


def normalize_execution(payload: object) -> dict:
    doc = object_schema(payload, "auditor-execution/1", {"source_id", "coverage", "records"})
    source = identifier(doc.get("source_id"), "source_id")
    coverage = []
    scopes = set()
    for raw in sequence(doc.get("coverage"), "coverage"):
        row = mapping(raw, "coverage")
        if set(row) != {"run_id", "layer", "coverage", "dependencies_complete"}:
            raise ValueError("coverage requires run_id, layer, coverage, dependencies_complete")
        row = dict(row)
        key = tuple(identifier(row[field], field) for field in ("run_id", "layer"))
        if key in scopes:
            raise ValueError("duplicate coverage scope")
        scopes.add(key)
        choice(row["coverage"], {"complete", "partial", "unknown"}, "coverage")
        boolean(row["dependencies_complete"], "dependencies_complete")
        coverage.append(row)
    records, seen = [], set()
    for raw in sequence(doc.get("records"), "records"):
        row = mapping(raw, "execution record")
        if set(row) - RECORD_FIELDS:
            raise ValueError("unsupported execution record fields")
        result = {}
        for field in ID_FIELDS:
            value = row.get(field)
            result[field] = None if value is None else identifier(value, field)
        for field in ("run_id", "layer", "attempt_id"):
            identifier(result[field], field)
        key = (result["run_id"], result["layer"], result["attempt_id"])
        if key in seen:
            raise ValueError("duplicate execution identity")
        seen.add(key)
        for field in TIME_FIELDS | USAGE_FIELDS:
            value = row.get(field)
            result[field] = None if value is None else integer(value, field, strings=True)
        if result["input_tokens"] is not None and sum(
            result[field] or 0 for field in ("cache_read_tokens", "cache_write_tokens")
        ) > result["input_tokens"]:
            raise ValueError("disjoint cache read/write subsets exceed input tokens")
        if (result["output_tokens"] is not None and result["reasoning_tokens"] is not None
                and result["reasoning_tokens"] > result["output_tokens"]):
            raise ValueError("reasoning subset exceeds output tokens")
        if (result["start_ns"] is not None and result["end_ns"] is not None
                and result["end_ns"] < result["start_ns"]):
            raise ValueError("execution ends before start")
        result["status"] = choice(row.get("status", "unknown"),
                                  {"ok", "error", "cancelled", "unknown"}, "status")
        reason = row.get("retry_reason")
        result["retry_reason"] = None if reason is None else choice(reason, RETRY_REASONS, "retry_reason")
        result["depends_on"] = None if row.get("depends_on") is None else ids(row["depends_on"], "depends_on")
        result["evidence_ref"] = identifier(row.get("evidence_ref"), "evidence_ref")
        records.append(result)
    return {"schema": "auditor-execution/1", "source_id": source,
            "coverage": coverage, "records": records}


def normalize_otlp_v2(payload: object, *, source_id: str) -> dict:
    """Only auditor-otlp/2's explicitly namespaced attributes identify attempts."""
    base = normalize_otlp(payload, source_id=source_id)
    doc = mapping(payload, "OTLP")
    metadata = object_schema(doc.get("auditorMetadata"), "auditor-otlp/2", {"coverage"})
    records = []
    originals = {}
    for resource in doc["resourceSpans"]:
        for scope in resource.get("scopeSpans", []):
            for span in scope.get("spans", []):
                originals[(span["traceId"].lower(), span["spanId"].lower())] = span
    for normalized in base["spans"]:
        span = originals[(normalized["trace_id"], normalized["span_id"])]
        attrs = {item["key"]: item["value"] for item in span.get("attributes", [])}
        marker = attrs.get("auditor.record_schema")
        if marker is None:
            continue
        if marker != {"stringValue": "auditor-attempt/1"}:
            raise ValueError("unsupported auditor.record_schema")
        row = {"evidence_ref": normalized["trace_id"] + "." + normalized["span_id"],
               "status": normalized["status"]}
        if row["status"] == "unset":
            row["status"] = "unknown"
        for field in ID_FIELDS | {"retry_reason"}:
            value = attrs.get("auditor." + field)
            if value is not None:
                value = mapping(value, field)
                if set(value) != {"stringValue"}:
                    raise ValueError(f"{field} requires stringValue")
                row[field] = value["stringValue"]
        for field in USAGE_FIELDS:
            value = attrs.get("auditor." + field)
            if value is not None:
                value = mapping(value, field)
                if set(value) != {"intValue"}:
                    raise ValueError(f"{field} requires intValue")
                row[field] = integer(value["intValue"], field, strings=True)
        for field in ("input_tokens", "output_tokens"):
            standard = normalized[field]
            if standard is not None:
                if row.get(field) is not None and row[field] != standard:
                    raise ValueError("conflicting standard and explicit token usage")
                row[field] = standard
        for field, otlp in (("start_ns", "start_unix_nano"), ("end_ns", "end_unix_nano")):
            row[field] = normalized[otlp]
        for field in ("deadline_ns", "cancel_ns"):
            value = attrs.get("auditor." + field)
            if value is not None:
                value = mapping(value, field)
                if set(value) != {"intValue"}:
                    raise ValueError(f"{field} requires intValue")
                row[field] = integer(value["intValue"], field, strings=True)
        value = attrs.get("auditor.depends_on")
        if value is not None:
            value = mapping(value, "depends_on")
            if set(value) != {"arrayValue"}:
                raise ValueError("depends_on requires arrayValue.values")
            array = mapping(value["arrayValue"], "depends_on arrayValue")
            if set(array) != {"values"}:
                raise ValueError("depends_on requires arrayValue.values")
            dependencies = []
            for entry in sequence(array["values"], "dependencies"):
                if not isinstance(entry, dict) or set(entry) != {"stringValue"}:
                    raise ValueError("dependency requires stringValue")
                dependencies.append(entry["stringValue"])
            row["depends_on"] = dependencies
        records.append(row)
    execution = normalize_execution({
        "schema": "auditor-execution/1", "source_id": source_id,
        "coverage": metadata.get("coverage"), "records": records,
    })
    return {"schema": "auditor-traces/2", "adapter": "otlp-json/2",
            "spans": base["spans"], "execution": execution,
            "limitations": base["limitations"] + [
                "Only explicitly marked auditor-attempt/1 spans enter execution accounting.",
                "Cache and reasoning tokens are components, never added to input/output totals.",
            ]}
