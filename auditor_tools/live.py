"""Short advisory feedback from a single explicitly selected execution run."""

from collections import defaultdict

from auditor_tools.contracts import identifier
from auditor_tools.execution import normalize_execution


def live_feedback(payload: object, *, run_id: str) -> dict:
    run_id = identifier(run_id, "run_id")
    doc = normalize_execution(payload)
    coverage = {row["layer"]: row["coverage"] for row in doc["coverage"]
                if row["run_id"] == run_id}
    records = [row for row in doc["records"] if row["run_id"] == run_id]
    if not records and not coverage:
        raise ValueError("selected run_id not found in execution evidence")

    parents = {(row["layer"], row["parent_attempt_id"])
               for row in records if row["parent_attempt_id"] is not None}
    groups = defaultdict(list)
    for row in records:
        layer = row["layer"]
        if row["parent_attempt_id"] is not None or (layer, row["attempt_id"]) in parents:
            continue
        start = row["start_ns"]
        if start is not None and row["clock_domain"] is not None:
            for kind, field in (("after-cancel", "cancel_ns"), ("after-deadline", "deadline_ns")):
                marker = row[field]
                if marker is not None and start > marker:
                    groups[kind, layer, None].append(row)
                    break  # Cite the same attempt only once for post-marker work.
        if row["logical_call_id"] is not None and row["retry_reason"] is not None:
            groups["repeated-retries", layer, row["logical_call_id"]].append(row)

    evidence_kinds = {
        "after-cancel": (
            "Attempts started after their recorded cancellation.",
            "Check cancellation before starting another attempt; preserve required cleanup and independently owned work.",
        ),
        "after-deadline": (
            "Attempts started after their recorded deadline.",
            "Check the remaining deadline before dispatching another attempt; preserve independently owned work.",
        ),
        "repeated-retries": (
            "Multiple explicitly marked retry attempts for one logical call.",
            "Trace the retry owner and check whether it can honor the remaining deadline without suppressing necessary recovery.",
        ),
    }
    ranked = []
    for (kind, layer, logical_id), rows in groups.items():
        if kind == "repeated-retries" and len(rows) < 2:
            continue
        observed, recommendation = evidence_kinds[kind]
        ranked.append({
            "kind": kind, "layer": layer, "logical_call_id": logical_id,
            "coverage": coverage.get(layer, "unknown"),
            "observed_attempts": len(rows),
            "evidence": [
                {"attempt_id": row["attempt_id"], "evidence_ref": row["evidence_ref"]}
                for row in sorted(rows, key=lambda row: row["attempt_id"])[:3]
            ],
            "observation": observed, "try": recommendation,
        })
    priority = {kind: index for index, kind in enumerate(evidence_kinds)}
    ranked.sort(key=lambda item: (
        priority[item["kind"]], -item["observed_attempts"],
        item["layer"], item["logical_call_id"] or "",
    ))
    return {
        "schema": "auditor-live-feedback/1", "source_id": doc["source_id"],
        "run_id": run_id, "observed_records": len(records), "findings": ranked[:3],
        "additional_findings": max(0, len(ranked) - 3),
        "limitations": [
            "Observed execution only; no source location, proven waste, or measured savings.",
            "Empty findings do not establish a clean run. Nested attempts and their known same-layer parents are excluded.",
        ],
    }
