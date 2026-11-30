import copy
import json
import unittest

from auditor_tools.execution import normalize_execution, normalize_otlp_v2
from auditor_tools.orchestration import analyze_orchestration
from auditor_tools.serving import review_serving
from test_offline_tooling import otlp_span, trace_document


def execution():
    return {
        "schema": "auditor-execution/1", "source_id": "synthetic",
        "coverage": [{"run_id": "run1", "layer": "tool", "coverage": "complete",
                      "dependencies_complete": True}],
        "records": [
            {"run_id": "run1", "layer": "tool", "attempt_id": "a", "logical_call_id": "c1",
             "start_ns": 10, "end_ns": 20, "clock_domain": "clock1", "depends_on": [],
             "evidence_ref": "e1", "deadline_ns": 15, "cancel_ns": 12},
            {"run_id": "run1", "layer": "tool", "attempt_id": "b", "logical_call_id": "c1",
             "start_ns": 20, "end_ns": 30, "clock_domain": "clock1", "depends_on": ["a"],
             "retry_reason": "timeout", "evidence_ref": "e2"},
            {"run_id": "run1", "layer": "tool", "attempt_id": "c", "logical_call_id": "c2",
             "start_ns": 20, "end_ns": 25, "clock_domain": "clock1", "depends_on": ["a"],
             "evidence_ref": "e3"},
        ],
    }


class ExecutionTests(unittest.TestCase):
    def test_scoped_retries_concurrency_critical_path_and_post_marker_work(self):
        result = analyze_orchestration(execution())["scopes"][0]
        self.assertEqual(result["observed_attempts"], 3)
        self.assertEqual(result["logical_calls"], 2)
        self.assertEqual(result["attempts_per_logical_call"], 1.5)
        self.assertEqual(result["observed_peak_concurrency"], 2)
        self.assertEqual(result["critical_path_work_ns"], 20)
        self.assertEqual(result["deadline_work_ns"], 5)
        self.assertEqual(result["cancel_work_ns"], 8)
        self.assertEqual(result["retry_reason_counts"], {"timeout": 1})

    def test_unknown_coverage_and_missing_ids_never_guess_grouping(self):
        for field in ("logical_call_id", "clock_domain", "end_ns", "depends_on"):
            doc = execution()
            doc["records"][0].pop(field)
            row = analyze_orchestration(doc)["scopes"][0]
            with self.subTest(field=field):
                if field == "logical_call_id":
                    self.assertIsNone(row["attempts_per_logical_call"])
                else:
                    self.assertIsNone(row["critical_path_work_ns"])
        doc = execution()
        doc["coverage"] = []
        row = analyze_orchestration(doc)["scopes"][0]
        self.assertIsNone(row["attempts_per_logical_call"])
        self.assertTrue(row["concurrency_is_lower_bound"])

    def test_parent_ancestry_does_not_establish_causal_path(self):
        doc = execution()
        doc["records"][1]["parent_attempt_id"] = "a"
        row = analyze_orchestration(doc)["scopes"][0]
        self.assertIsNone(row["critical_path_work_ns"])
        self.assertIsNone(row["observed_peak_concurrency"])
        self.assertIsNone(row["deadline_work_ns"])
        self.assertTrue(any("Nested" in message for message in row["unknowns"]))

    def test_skew_and_external_dependencies_remain_unknown(self):
        for mutation in (
            lambda doc: doc["records"][1].update(start_ns=19),
            lambda doc: doc["records"][1].update(depends_on=["outside"]),
            lambda doc: doc["records"][1].update(clock_domain="other"),
        ):
            doc = execution()
            mutation(doc)
            self.assertIsNone(analyze_orchestration(doc)["scopes"][0]["critical_path_work_ns"])

    def test_duplicate_invalid_intervals_cycles_and_unsupported_fields_fail(self):
        for mutation in (
            lambda doc: doc["records"].append(copy.deepcopy(doc["records"][0])),
            lambda doc: doc["records"][0].update(end_ns=9),
            lambda doc: doc["records"][0].update(start_ns=True),
            lambda doc: doc["records"][0].update(depends_on=["b"]),
            lambda doc: doc["records"][0].update(prompt="secret"),
            lambda doc: doc["records"][0].update(retry_reason="guessed"),
            lambda doc: doc["coverage"].append(copy.deepcopy(doc["coverage"][0])),
        ):
            doc = execution()
            mutation(doc)
            with self.subTest(doc=doc), self.assertRaises(ValueError):
                analyze_orchestration(doc)

    def test_id_scope_and_counts_are_never_multiplied_across_layers(self):
        doc = execution()
        doc["records"].append({**doc["records"][0], "layer": "provider"})
        results = analyze_orchestration(doc)["scopes"]
        self.assertEqual(len(results), 2)
        self.assertEqual(sum(row["observed_attempts"] for row in results), 4)
        self.assertIsNone(results[0]["attempts_per_logical_call"])

    def test_zero_length_half_open_intervals_do_not_add_concurrency(self):
        doc = execution()
        for row in doc["records"]:
            row.update(start_ns=10, end_ns=10, depends_on=[])
        result = analyze_orchestration(doc)["scopes"][0]
        self.assertEqual(result["observed_peak_concurrency"], 0)
        self.assertEqual(result["critical_path_work_ns"], 0)

    def test_long_reverse_ordered_causal_chain_does_not_depend_on_recursion_limit(self):
        doc = execution()
        doc["records"] = [
            {"run_id": "run1", "layer": "tool", "attempt_id": f"a{i}",
             "start_ns": i, "end_ns": i + 1, "clock_domain": "clock1",
             "depends_on": [f"a{i-1}"] if i else [], "evidence_ref": f"e{i}"}
            for i in reversed(range(2000))
        ]
        result = analyze_orchestration(doc)["scopes"][0]
        self.assertEqual(result["critical_path_work_ns"], 2000)
        self.assertEqual(result["observed_peak_concurrency"], 1)

    def test_explicit_v2_otlp_allowlist_usage_and_coverage(self):
        span = otlp_span()
        for field, value in {
            "record_schema": "auditor-attempt/1", "run_id": "r1", "layer": "model",
            "attempt_id": "a1", "logical_call_id": "c1", "model_version": "m2",
            "clock_domain": "server",
        }.items():
            span["attributes"].append({"key": "auditor." + field, "value": {"stringValue": value}})
        span["attributes"].extend([
            {"key": "auditor.reasoning_tokens", "value": {"intValue": "4"}},
            {"key": "auditor.cache_read_tokens", "value": {"intValue": "5"}},
        ])
        payload = trace_document(span)
        payload["auditorMetadata"] = {"schema": "auditor-otlp/2", "coverage": []}
        result = normalize_otlp_v2(payload, source_id="s1")
        record = result["execution"]["records"][0]
        self.assertEqual(record["input_tokens"], 12)
        self.assertEqual(record["reasoning_tokens"], 4)
        self.assertEqual(record["cache_read_tokens"], 5)
        self.assertEqual(record["model_version"], "m2")
        self.assertNotIn("PRIVATE", json.dumps(result))
        del span["attributes"][-1]
        payload["resourceSpans"][0]["scopeSpans"][0]["spans"].append(otlp_span(2))
        self.assertEqual(len(normalize_otlp_v2(payload, source_id="s1")["execution"]["records"]), 1)

    def test_v2_requires_schema_and_does_not_infer_attempt_from_span(self):
        payload = trace_document(otlp_span())
        with self.assertRaises(ValueError):
            normalize_otlp_v2(payload, source_id="s1")
        payload["auditorMetadata"] = {"schema": "auditor-otlp/2", "coverage": []}
        self.assertEqual(normalize_otlp_v2(payload, source_id="s1")["execution"]["records"], [])

    def test_execution_normalization_is_idempotent(self):
        normalized = normalize_execution(execution())
        self.assertEqual(normalize_execution(normalized), normalized)

    def test_usage_subsets_cannot_exceed_inclusive_totals(self):
        for usage in (
            {"input_tokens": 10, "cache_read_tokens": 8, "cache_write_tokens": 3},
            {"output_tokens": 2, "reasoning_tokens": 3},
        ):
            doc = execution()
            doc["records"][0].update(usage)
            with self.assertRaises(ValueError):
                normalize_execution(doc)
        doc = execution()
        doc["records"][0].update(cache_read_tokens=5)
        self.assertIsNone(normalize_execution(doc)["records"][0]["input_tokens"])

    def test_v2_refs_distinguish_same_span_ids_in_different_traces(self):
        first = otlp_span()
        first["attributes"].extend(
            {"key": "auditor." + key, "value": {"stringValue": value}} for key, value in {
                "record_schema": "auditor-attempt/1", "run_id": "r1", "layer": "tool", "attempt_id": "a1",
            }.items()
        )
        second = copy.deepcopy(first)
        second["traceId"] = "b" * 32
        second["attributes"][-1]["value"]["stringValue"] = "a2"
        doc = trace_document(first, second)
        doc["auditorMetadata"] = {"schema": "auditor-otlp/2", "coverage": []}
        records = normalize_otlp_v2(doc, source_id="s1")["execution"]["records"]
        self.assertNotEqual(records[0]["evidence_ref"], records[1]["evidence_ref"])


def serving():
    return {"schema": "auditor-serving/1", "scenario": "chat", "model_version": "m1",
            "hardware_id": "gpu1", "conditions_id": "warm", "coverage": "complete",
            "observations": [{"id": f"r{i}", "kind": "request", "metrics": {
                "ttft_ms": i + 1, "request_latency_ms": 100,
                "queue_ms": 1, "prefill_ms": 2, "decode_ms": 3,
            }, "evidence_refs": ["e1"]} for i in range(20)]}


class ServingTests(unittest.TestCase):
    def test_serving_metrics_have_separate_units_denominators_and_unknowns(self):
        doc = serving()
        doc["observations"].extend([
            {"id": "token1", "kind": "token_interval", "metrics": {"inter_token_ms": 5}, "evidence_refs": ["e2"]},
            {"id": "gpu1", "kind": "resource_sample", "metrics": {
                "batch_size": 4, "kv_cache_pressure": .9, "accelerator_utilization": .4,
            }, "evidence_refs": ["e3"]},
        ])
        result = review_serving(doc)
        self.assertEqual(result["metrics"]["ttft_ms"]["p95"], 19)
        self.assertEqual(result["metrics"]["queue_ms"]["mean"], 1)
        self.assertEqual(result["metrics"]["inter_token_ms"]["observations"], 1)
        self.assertIsNone(result["metrics"]["inter_token_ms"]["mean"])
        self.assertEqual(result["metrics"]["kv_cache_pressure"]["unit"], "ratio")
        self.assertNotIn("savings", result)

    def test_missing_and_partial_are_not_zero_or_population_claims(self):
        doc = serving()
        doc["coverage"] = "partial"
        doc["observations"] = doc["observations"][:4]
        result = review_serving(doc)
        self.assertEqual(result["coverage"], "partial")
        self.assertIsNone(result["metrics"]["ttft_ms"]["mean"])
        self.assertIsNone(result["metrics"]["accelerator_utilization"]["p95"])

    def test_reject_invalid_metric_boundaries_types_and_population_mixing(self):
        for metric, value in (("ttft_ms", -1), ("ttft_ms", True), ("ttft_ms", 101),
                              ("inter_token_ms", 1), ("prompt", "secret")):
            doc = serving()
            doc["observations"][0]["metrics"][metric] = value
            with self.subTest(metric=metric, value=value), self.assertRaises(ValueError):
                review_serving(doc)
        for metric, value in (("accelerator_utilization", 1.1), ("kv_cache_pressure", -1),
                              ("batch_size", 0), ("batch_size", 1.5)):
            doc = serving()
            doc["observations"] = [{"id": "g1", "kind": "resource_sample",
                                    "metrics": {metric: value}, "evidence_refs": ["e1"]}]
            with self.subTest(metric=metric, value=value), self.assertRaises(ValueError):
                review_serving(doc)


if __name__ == "__main__":
    unittest.main()
