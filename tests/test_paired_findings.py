import copy
import unittest

from auditor_tools.findings import finding_records, match_findings
from auditor_tools.paired import compare_paired


def paired(count=20):
    run = {"schema": "auditor-paired-run/1", "scenario": "chat", "workload_id": "w1",
           "quality_contract_id": "q1", "conditions_id": "c1", "pairing_id": "p1",
           "revision": "base", "coverage": "complete", "independent_pairs": True,
           "pairs": [{"id": f"p{i}", "metrics": {"quality": .9, "latency": 10 + i % 2}}
                     for i in range(count)]}
    candidate = copy.deepcopy(run)
    candidate["revision"] = "candidate"
    for row in candidate["pairs"]:
        row["metrics"]["latency"] -= 2
    policy = {"schema": "auditor-paired-policy/1", "approved": True, "quality_contract_id": "q1",
              "confidence": .95, "resamples": 1000, "seed": 17, "min_pairs": 5,
              "limits": [
                  {"metric": "quality", "role": "quality", "direction": "higher", "max_degradation": .1},
                  {"metric": "latency", "role": "efficiency", "direction": "lower", "max_degradation": 0},
              ]}
    return run, candidate, policy


def finding_input():
    return {"schema": "auditor-findings-input/1", "run_id": "r1", "revision": "v1",
            "evidence_refs": ["e1", "e2"], "findings": [{
                "scenario": "chat", "rule_id": "duplicate-read", "target_id": "retriever",
                "confidence": "high", "evidence_level": "measured", "safeguards": ["auth", "freshness"],
                "evidence_refs": ["e1"],
                "verification": {"status": "unverified", "evidence_refs": []},
            }]}


class PairedTests(unittest.TestCase):
    def test_all_success_small_sample_does_not_prove_noninferiority(self):
        before, after, policy = paired(5)
        for run in (before, after):
            for row in run["pairs"]:
                row["metrics"]["quality"] = 1
        result = compare_paired(before, after, policy)
        self.assertEqual(result["status"], "inconclusive")
        quality = next(row for row in result["checks"] if row["role"] == "quality")
        self.assertGreater(quality["interval"][1], .1)
        self.assertNotEqual(*quality["interval"])

    def test_pass_requires_quality_bound_and_is_exactly_reproducible(self):
        before, after, policy = paired(100)
        policy["limits"][0]["max_degradation"] = .3
        first = compare_paired(before, after, policy)
        self.assertEqual(first["status"], "pass")
        self.assertEqual(compare_paired(before, after, policy), first)
        self.assertEqual(len(first["input_digest"]), 64)
        latency = next(row for row in first["checks"] if row["role"] == "efficiency")
        self.assertEqual(latency["interval"], [-2, -2])

    def test_regression_and_inconclusive_metrics_are_separate(self):
        before, after, policy = paired()
        for row in after["pairs"]:
            row["metrics"]["latency"] = 100
        result = compare_paired(before, after, policy)
        self.assertEqual(result["status"], "fail")
        self.assertEqual({row["status"] for row in result["checks"]}, {"fail", "inconclusive"})

    def test_partial_unmatched_missing_dependent_and_mismatched_are_inconclusive(self):
        for mutate in (
            lambda run: run.update(coverage="partial"),
            lambda run: run.update(independent_pairs=False),
            lambda run: run.update(conditions_id="different"),
            lambda run: run["pairs"].pop(),
            lambda run: run["pairs"][0]["metrics"].update(quality=None),
        ):
            before, after, policy = paired()
            mutate(after)
            with self.subTest(after=after):
                self.assertEqual(compare_paired(before, after, policy)["status"], "inconclusive")

    def test_invalid_approval_margin_schema_duplicate_and_sampling_parameters(self):
        for mutation in (
            lambda before, after, policy: policy.update(approved=False),
            lambda before, after, policy: policy.update(seed=True),
            lambda before, after, policy: policy.update(resamples=10),
            lambda before, after, policy: policy.update(confidence=.999),
            lambda before, after, policy: policy["limits"][0].update(max_degradation=-.1),
            lambda before, after, policy: policy["limits"].pop(0),
            lambda before, after, policy: after["pairs"].append(copy.deepcopy(after["pairs"][0])),
            lambda before, after, policy: after["pairs"][0]["metrics"].update(quality=1.1),
            lambda before, after, policy: after["pairs"][0]["metrics"].update(latency=float("inf")),
            lambda before, after, policy: after.update(raw_prompt="secret"),
        ):
            before, after, policy = paired()
            mutation(before, after, policy)
            with self.subTest(policy=policy), self.assertRaises(ValueError):
                compare_paired(before, after, policy)


class FindingTests(unittest.TestCase):
    def test_stable_identity_survives_run_revision_confidence_and_evidence_changes(self):
        before = finding_records(finding_input())
        doc = finding_input()
        doc.update(run_id="r2", revision="v2")
        doc["findings"][0].update(confidence="medium", evidence_level="static", evidence_refs=["e2"])
        after = finding_records(doc)
        self.assertEqual(before["findings"][0]["id"], after["findings"][0]["id"])
        self.assertEqual(match_findings(before, after)["matches"][0]["status"], "matched")

    def test_omission_never_establishes_resolution(self):
        before = finding_records(finding_input())
        doc = finding_input()
        doc["findings"] = []
        row = match_findings(before, finding_records(doc))["matches"][0]
        self.assertEqual(row["status"], "not_observed")
        self.assertEqual(row["verification"]["status"], "inconclusive")

    def test_explicit_resolution_requires_separate_evidence(self):
        before = finding_records(finding_input())
        doc = finding_input()
        doc["findings"][0]["verification"] = {"status": "resolved", "evidence_refs": ["e2"]}
        after = finding_records(doc)
        self.assertEqual(match_findings(before, after)["matches"][0]["verification"]["status"], "resolved")

    def test_invalid_refs_duplicates_hypothesis_resolution_and_identity_tampering(self):
        for mutation in (
            lambda doc: doc["findings"].append(copy.deepcopy(doc["findings"][0])),
            lambda doc: doc["findings"][0].update(evidence_refs=["absent"]),
            lambda doc: doc["findings"][0].update(verification={"status": "resolved", "evidence_refs": []}),
            lambda doc: doc["findings"][0].update(evidence_level="hypothesis",
                verification={"status": "resolved", "evidence_refs": ["e2"]}),
            lambda doc: doc["findings"][0].update(raw_prompt="private"),
        ):
            doc = finding_input()
            mutation(doc)
            with self.subTest(doc=doc), self.assertRaises(ValueError):
                finding_records(doc)
        doc = finding_records(finding_input())
        doc["findings"][0]["target_id"] = "tampered"
        with self.assertRaisesRegex(ValueError, "identity"):
            match_findings(doc, doc)


if __name__ == "__main__":
    unittest.main()
