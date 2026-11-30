"""Reproducible paired mean-difference bootstrap, not a point-estimate gate."""

import math
import random
from statistics import mean

from auditor_tools.contracts import identifier, integer, mapping, number, sequence
from auditor_tools.evidence import boolean, choice, digest, object_schema


MATCH_FIELDS = ("scenario", "workload_id", "quality_contract_id", "conditions_id", "pairing_id")


def _run(payload):
    doc = object_schema(payload, "auditor-paired-run/1",
                        set(MATCH_FIELDS) | {"revision", "coverage", "independent_pairs", "pairs"})
    for field in MATCH_FIELDS + ("revision",):
        identifier(doc.get(field), field)
    choice(doc.get("coverage"), {"complete", "partial", "unknown"}, "coverage")
    boolean(doc.get("independent_pairs"), "independent_pairs")
    rows = {}
    for raw in sequence(doc.get("pairs"), "pairs"):
        row = mapping(raw, "pair")
        if set(row) != {"id", "metrics"}:
            raise ValueError("pair needs id and metrics")
        key = identifier(row["id"], "pair id")
        if key in rows:
            raise ValueError("duplicate pair id")
        metrics = mapping(row["metrics"], "metrics")
        if not metrics:
            raise ValueError("empty pair metrics")
        rows[key] = {identifier(name, "metric"): (
            None if value is None else number(value, name)
        ) for name, value in metrics.items()}
    return doc, rows


def compare_paired(baseline: object, candidate: object, policy: object) -> dict:
    left, before = _run(baseline)
    right, after = _run(candidate)
    rule = object_schema(policy, "auditor-paired-policy/1", {
        "approved", "quality_contract_id", "confidence", "resamples", "seed",
        "min_pairs", "limits",
    })
    if rule.get("approved") is not True:
        raise ValueError("comparison policy must be explicitly approved")
    if rule.get("quality_contract_id") != left["quality_contract_id"]:
        raise ValueError("policy quality contract mismatch")
    confidence = number(rule.get("confidence"), "confidence")
    if not 0.8 <= confidence <= 0.999:
        raise ValueError("confidence must be between .8 and .999")
    count = integer(rule.get("resamples"), "resamples")
    minimum = integer(rule.get("min_pairs"), "min_pairs")
    seed = integer(rule.get("seed"), "seed")
    if not 1000 <= count <= 100000 or not 5 <= minimum <= 100000:
        raise ValueError("require 1000..100000 resamples and 5..100000 minimum pairs")
    limits, names = [], set()
    for raw in sequence(rule.get("limits"), "limits"):
        limit = mapping(raw, "limit")
        if set(limit) != {"metric", "role", "direction", "max_degradation"}:
            raise ValueError("limit requires metric, role, direction, max_degradation")
        metric = identifier(limit["metric"], "metric")
        if metric in names:
            raise ValueError("duplicate metric limit")
        names.add(metric)
        choice(limit["role"], {"quality", "efficiency"}, "role")
        choice(limit["direction"], {"lower", "higher"}, "direction")
        number(limit["max_degradation"], "max_degradation")
        if limit["role"] == "quality":
            if limit["max_degradation"] > 1:
                raise ValueError("quality margin must be in [0,1]")
            for run in (before, after):
                if any(values.get(metric) is not None and not 0 <= values[metric] <= 1
                       for values in run.values()):
                    raise ValueError("quality scores must be bounded in [0,1]")
        limits.append(limit)
    if not any(row["role"] == "quality" for row in limits) or not any(
        row["role"] == "efficiency" for row in limits
    ):
        raise ValueError("require both quality non-inferiority and efficiency limits")
    gaps = []
    if any(left[field] != right[field] for field in MATCH_FIELDS):
        gaps.append("Matching scenario/workload/quality/conditions/pairing contracts required.")
    if set(before) != set(after):
        gaps.append("Pair IDs differ; unmatched observations are not silently dropped.")
    if any(doc["coverage"] != "complete" or not doc["independent_pairs"] for doc in (left, right)):
        gaps.append("Complete coverage and an externally justified independent-pair design required.")
    keys = sorted(set(before) & set(after))
    if len(keys) < minimum:
        gaps.append("Insufficient independent matched pairs.")
    if len(keys) * count * len(limits) > 20_000_000:
        raise ValueError("comparison exceeds 20 million bootstrap draws; reduce supplied design")
    checks = []
    # Bonferroni-adjusted two-sided percentile intervals for the declared family.
    tail = (1 - confidence) / (2 * len(limits))
    if count * tail < 10:
        raise ValueError("too few resamples for requested family-wise confidence")
    for limit in sorted(limits, key=lambda row: row["metric"]):
        metric = limit["metric"]
        missing = any(before[key].get(metric) is None or after[key].get(metric) is None for key in keys)
        differences = [] if missing else [
            (after[key][metric] - before[key][metric]) * (1 if limit["direction"] == "lower" else -1)
            for key in keys
        ]
        interval = None
        status = "inconclusive"
        reason = "; ".join(gaps) if gaps else None
        if missing:
            reason = "Required paired metric is missing; unknown is not zero."
        elif not gaps:
            rng = random.Random(seed)
            samples = sorted(mean(rng.choices(differences, k=len(keys))) for _ in range(count))
            interval = [samples[math.floor(tail * (count - 1))],
                        samples[math.ceil((1 - tail) * (count - 1))]]
            if limit["role"] == "quality":
                # A bounded paired-difference interval stays honest on all-success samples.
                radius = math.sqrt(2 * math.log(2 * len(limits) / (1 - confidence)) / len(keys))
                interval = [max(-1, mean(differences) - radius), min(1, mean(differences) + radius)]
            threshold = limit["max_degradation"]
            status = "pass" if interval[1] <= threshold else (
                "fail" if interval[0] > threshold else "inconclusive"
            )
        checks.append({
            **limit, "pairs": len(keys), "mean_degradation": mean(differences) if differences else None,
            "interval": interval, "status": status, "reason": reason,
            "interval_method": "bounded-hoeffding" if limit["role"] == "quality" else "percentile-bootstrap",
        })
    statuses = {row["status"] for row in checks}
    return {
        "schema": "auditor-paired-comparison/1",
        "status": "fail" if "fail" in statuses else ("pass" if statuses == {"pass"} else "inconclusive"),
        "method": "paired-bootstrap-efficiency-hoeffding-quality-bonferroni/1",
        "confidence": confidence, "seed": seed, "resamples": count,
        "input_digest": digest({"baseline": baseline, "candidate": candidate, "policy": policy}),
        "checks": checks,
        "limitations": [
            "Conditional statistical evidence, not proof of equivalence or causal savings.",
            "Independent representative pair sampling, approved margins and matching design are external assertions.",
            "Percentile bootstrap can be optimistic for small/degenerate samples; no population guarantee.",
            "Repeated looks and post-hoc metric/policy selection invalidate nominal coverage.",
            "This is separate from the existing deterministic point-estimate budget gate.",
        ],
    }
