"""Opt-in inference-serving summaries, independent of application call savings."""

import math
from statistics import mean, median

from auditor_tools.contracts import identifier, mapping, number, sequence
from auditor_tools.evidence import choice, ids, object_schema


METRICS = {
    "ttft_ms": "ms", "inter_token_ms": "ms", "queue_ms": "ms",
    "prefill_ms": "ms", "decode_ms": "ms", "request_latency_ms": "ms",
    "batch_size": "requests", "kv_cache_pressure": "ratio",
    "accelerator_utilization": "ratio",
}


def review_serving(payload: object) -> dict:
    doc = object_schema(payload, "auditor-serving/1", {
        "scenario", "model_version", "hardware_id", "conditions_id", "coverage", "observations",
    })
    context = {key: identifier(doc.get(key), key)
               for key in ("scenario", "model_version", "hardware_id", "conditions_id")}
    coverage = choice(doc.get("coverage"), {"complete", "partial", "unknown"}, "coverage")
    values = {key: [] for key in METRICS}
    seen, refs = set(), set()
    for raw in sequence(doc.get("observations"), "observations"):
        row = mapping(raw, "observation")
        if set(row) != {"id", "kind", "metrics", "evidence_refs"}:
            raise ValueError("observation needs id, kind, metrics, evidence_refs")
        key = identifier(row["id"], "observation id")
        if key in seen:
            raise ValueError("duplicate serving observation")
        seen.add(key)
        kind = choice(row["kind"], {"request", "token_interval", "resource_sample"}, "kind")
        evidence = ids(row["evidence_refs"], "evidence_refs")
        if not evidence:
            raise ValueError("serving observation requires evidence")
        refs.update(evidence)
        metrics = mapping(row["metrics"], "serving metrics")
        allowed = ({"inter_token_ms"} if kind == "token_interval" else (
            {"kv_cache_pressure", "accelerator_utilization", "batch_size"} if kind == "resource_sample"
            else {"ttft_ms", "queue_ms", "prefill_ms", "decode_ms", "request_latency_ms"}
        ))
        if not metrics or not set(metrics) <= allowed:
            raise ValueError("unsupported metric for serving observation kind")
        for metric, raw_value in metrics.items():
            if raw_value is None:
                continue
            value = number(raw_value, metric)
            if METRICS[metric] == "ratio" and value > 1:
                raise ValueError(f"{metric} must be in [0,1]")
            if metric == "batch_size" and (value < 1 or not value.is_integer()):
                raise ValueError("batch_size must be a positive integer")
            values[metric].append(value)
        if metrics.get("request_latency_ms") is not None and any(
            metrics.get(metric) is not None and metrics[metric] > metrics["request_latency_ms"]
            for metric in ("ttft_ms", "queue_ms", "prefill_ms", "decode_ms")
        ):
            raise ValueError("serving component exceeds request latency")
    summaries = {}
    for metric, samples in values.items():
        ordered = sorted(samples)
        summaries[metric] = {
            "unit": METRICS[metric], "observations": len(samples),
            "mean": mean(samples) if len(samples) >= 5 else None,
            "median": median(samples) if len(samples) >= 5 else None,
            "p95": ordered[math.ceil(.95 * len(samples)) - 1] if len(samples) >= 20 else None,
        }
    return {"schema": "auditor-serving-review/1", **context, "coverage": coverage,
            "metrics": summaries, "evidence_refs": sorted(refs),
            "limitations": [
                "Supplied sanitized observations only; no provider access, collection or workload replay.",
                "Request, token-interval and resource-sample denominators are separate and may be correlated.",
                "TTFT includes only the supplied measurement definition; client/server boundaries must be documented.",
                "Prefill/decode/queue phases may overlap; never add them or infer missing phases.",
                "KV pressure and utilization do not establish bottlenecks or safe capacity changes.",
                "No application-call, monetary savings or validated optimization is inferred.",
                "Means/medians need 5 observations; p95 needs 20. Partial coverage is not a population estimate.",
            ]}
