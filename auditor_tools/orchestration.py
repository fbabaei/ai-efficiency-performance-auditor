"""Deterministic, layer-scoped analysis of supplied explicit attempt evidence."""

from collections import Counter
from graphlib import CycleError, TopologicalSorter

from auditor_tools.execution import normalize_execution


def analyze_orchestration(payload: object) -> dict:
    doc = normalize_execution(payload)
    scopes = {(row["run_id"], row["layer"]): row for row in doc["coverage"]}
    grouped = {}
    for row in doc["records"]:
        grouped.setdefault((row["run_id"], row["layer"]), []).append(row)
    results = []
    for key, records in sorted(grouped.items()):
        coverage = scopes.get(key, {})
        complete = coverage.get("coverage") == "complete"
        logical = [row["logical_call_id"] for row in records]
        known_logical = set(logical) - {None}
        exact = complete and all(value is not None for value in logical)
        timed = [row for row in records if row["start_ns"] is not None
                 and row["end_ns"] is not None]
        clocks = {row["clock_domain"] for row in records}
        same_clock = len(clocks) == 1 and None not in clocks
        timing_complete = len(timed) == len(records) and same_clock
        nested = any(row["parent_attempt_id"] is not None for row in records)
        concurrency = None
        if same_clock and timed and not nested:
            events = sorted((time, delta) for row in timed if row["end_ns"] > row["start_ns"]
                            for time, delta in ((row["start_ns"], 1), (row["end_ns"], -1)))
            active = concurrency = 0
            for _, delta in events:
                active += delta
                concurrency = max(concurrency, active)
        by_id = {row["attempt_id"]: row for row in records}
        reasons = []
        graph_known = (complete and coverage.get("dependencies_complete") is True
                       and timing_complete and all(row["depends_on"] is not None for row in records))
        if not graph_known:
            reasons.append("Critical path requires complete explicit dependencies and same-clock timing.")
        if nested:
            graph_known = False
            reasons.append("Nested attempts are not flattened into a non-overlapping causal path.")
        if any(dep not in by_id for row in records for dep in row["depends_on"] or []):
            graph_known = False
            reasons.append("Dependency references leave this run/layer; no cross-layer guess.")
        dependencies = {
            key: tuple(dep for dep in row["depends_on"] or [] if dep in by_id)
            for key, row in by_id.items()
        }
        distances = {}
        try:
            for attempt_id in TopologicalSorter(dependencies).static_order():
                row = by_id[attempt_id]
                start, end = row["start_ns"], row["end_ns"]
                weight = end - start if start is not None and end is not None else 0
                distances[attempt_id] = weight + max(
                    (distances[dep] for dep in dependencies[attempt_id]), default=0,
                )
        except CycleError as error:
            raise ValueError("cyclic causal dependencies") from error
        if timing_complete and any(
            by_id[dep]["end_ns"] > row["start_ns"]
            for row in records for dep in row["depends_on"] or [] if dep in by_id
        ):
            graph_known = False
            reasons.append("Causal timing is overlapping/skewed; critical path is unknown.")
        work = {}
        for marker in ("deadline_ns", "cancel_ns"):
            eligible = [row for row in timed if row[marker] is not None and row["clock_domain"]]
            work[marker.replace("_ns", "_work_ns")] = (
                sum(max(0, row["end_ns"] - max(row["start_ns"], row[marker])) for row in eligible)
                if eligible and not nested else None
            )
            work[marker.replace("_ns", "_observations")] = len(eligible)
        results.append({
            "run_id": key[0], "layer": key[1],
            "coverage": coverage.get("coverage", "unknown"),
            "observed_attempts": len(records),
            "logical_calls": len(known_logical) if exact else None,
            "observed_logical_call_lower_bound": len(known_logical),
            "attempts_per_logical_call": len(records) / len(known_logical) if exact else None,
            "retry_reason_counts": dict(sorted(Counter(
                row["retry_reason"] for row in records if row["retry_reason"] is not None
            ).items())),
            "observed_peak_concurrency": concurrency,
            "concurrency_is_lower_bound": not (complete and timing_complete and not nested),
            "critical_path_work_ns": max(distances.values(), default=0) if graph_known else None,
            **work, "unknowns": reasons,
            "evidence_refs": [row["evidence_ref"] for row in records],
        })
    return {
        "schema": "auditor-orchestration/1", "source_id": doc["source_id"], "scopes": results,
        "limitations": [
            "No cross-layer multiplication or argument/name/time-based retry grouping.",
            "Nested attempts suppress aggregate concurrency and post-marker work to avoid wrapper double counting.",
            "Critical path is sum of attempt durations on explicit causal edges, excluding unobserved waits.",
            "Post-marker work sums observed attempt-time, not unique wall time or proven avoidable waste.",
            "Unknown or missing markers, logical IDs and timings are never interpreted as zero.",
        ],
    }
