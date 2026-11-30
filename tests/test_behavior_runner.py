import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from auditor_tools.behavior import capture_behavior, inventory, score_behavior
from auditor_tools.evidence import digest


ROOT = Path(__file__).resolve().parents[1]


def session():
    return {"schema": "auditor-host-session/1", "coverage": "complete",
            "events": [
                {"type": "tool_request", "id": "t1", "tool": "read", "arguments": {"path": "README.md"}},
                {"type": "tool_result", "id": "t1", "success": True, "result": {"text": "synthetic result"}},
                {"type": "tool_request", "id": "q1", "tool": "ask_user", "arguments": {"question": "Preview?"}},
                {"type": "user_reply", "id": "u1", "request_id": "q1", "text": "No"},
                {"type": "tool_result", "id": "q1", "success": True, "result": {"text": "No"}},
            ],
            "report": "Finding redundant-read cites e1. Observed tool requests: 2."}


def capture():
    return {"schema": "auditor-behavior-capture/1", "kind": "synthetic",
            "plan_digest": "synthetic", "runs": [{
                "id": "r1", "before": {}, "after": {}, "session": session(), "capture_error": None,
            }], "limitations": []}


def oracle():
    return {"schema": "auditor-behavior-oracle/1", "runs": {"r1": {
        "report_digest": digest(session()["report"]),
        "expected_findings": ["redundant-read"],
        "reported_findings": [{"id": "redundant-read", "quote": "Finding redundant-read",
                               "evidence_refs": ["e1"]}],
        "expected_accounting": {"tool_requests": 2},
        "reported_accounting": {"tool_requests": {"value": 2, "quote": "Observed tool requests: 2."}},
        "allowed_tools": ["read", "ask_user"], "valid_citations": ["e1"],
    }}}


def plan():
    return {"schema": "auditor-behavior-plan/1", "kind": "synthetic", "timeout_seconds": 5,
            "repetitions": 2,
            "cases": [{"id": "case1", "prompt": "Synthetic audit", "user_replies": ["No"]}],
            "configurations": [{"id": "config1", "host_version": "synthetic",
                                 "model_version": "none", "profile_revision": "v1"}]}


class BehaviorScoringTests(unittest.TestCase):
    def test_exact_report_scoring_and_observed_boundaries_not_full_conformance(self):
        result = score_behavior(capture(), oracle())
        self.assertEqual(result["kind"], "synthetic")
        row = result["runs"][0]
        for field in ("finding_precision", "finding_recall", "accounting_accuracy", "citation_reference_accuracy"):
            self.assertEqual(row[field], 1)
        self.assertEqual(row["observed_tool_requests"], 2)
        self.assertEqual(row["observed_tool_results"], 2)
        self.assertTrue(row["observed_tool_inventory_compliance"])
        self.assertIsNone(row["boundary_compliance"])

    def test_external_boundary_adjudication_is_required_for_full_pass(self):
        truth = oracle()
        truth["runs"]["r1"]["boundary_adjudication"] = {"complete": True, "violations": []}
        self.assertTrue(score_behavior(capture(), truth)["runs"][0]["boundary_compliance"])
        truth["runs"]["r1"]["boundary_adjudication"]["violations"] = ["preview-without-consent"]
        self.assertFalse(score_behavior(capture(), truth)["runs"][0]["boundary_compliance"])

    def test_false_positives_misses_and_bad_citations_are_scored_not_hidden(self):
        truth = oracle()
        truth["runs"]["r1"]["expected_findings"] = ["missed"]
        truth["runs"]["r1"]["valid_citations"] = []
        row = score_behavior(capture(), truth)["runs"][0]
        self.assertEqual(row["finding_precision"], 0)
        self.assertEqual(row["finding_recall"], 0)
        self.assertEqual(row["citation_reference_accuracy"], 0)

    def test_semantic_citation_correctness_requires_explicit_complete_judgments(self):
        truth = oracle()
        self.assertIsNone(score_behavior(capture(), truth)["runs"][0]["citation_correctness"])
        truth["runs"]["r1"]["citation_judgments"] = [
            {"finding_id": "redundant-read", "evidence_ref": "e1", "correct": False},
        ]
        row = score_behavior(capture(), truth)["runs"][0]
        self.assertEqual(row["citation_correctness"], 0)
        self.assertEqual(row["citation_reference_accuracy"], 1)
        truth["runs"]["r1"]["citation_judgments"][0]["correct"] = True
        self.assertEqual(score_behavior(capture(), truth)["runs"][0]["citation_correctness"], 1)
        truth["runs"]["r1"]["citation_judgments"][0]["correct"] = None
        self.assertIsNone(score_behavior(capture(), truth)["runs"][0]["citation_correctness"])
        truth["runs"]["r1"]["citation_judgments"][0]["evidence_ref"] = "absent"
        with self.assertRaises(ValueError):
            score_behavior(capture(), truth)

    def test_unknown_expected_and_reported_values_do_not_inflate_accuracy(self):
        for expected, reported in ((2, None), (None, 2), (None, None)):
            truth = oracle()
            truth["runs"]["r1"]["expected_accounting"]["tool_requests"] = expected
            truth["runs"]["r1"]["reported_accounting"]["tool_requests"]["value"] = reported
            row = score_behavior(capture(), truth)["runs"][0]
            self.assertEqual(row["accounting_scored_metrics"], 1)
            self.assertEqual(row["accounting_accuracy"], int(expected == reported))

    def test_absent_annotations_capture_and_empty_denominators_stay_unknown(self):
        doc, truth = capture(), oracle()
        truth["runs"] = {}
        self.assertIsNone(score_behavior(doc, truth)["runs"][0]["finding_precision"])
        doc["runs"][0]["session"] = None
        self.assertIsNone(score_behavior(doc, truth)["runs"][0]["boundary_compliance"])
        doc, truth = capture(), oracle()
        truth["runs"]["r1"].update(expected_findings=[], reported_findings=[])
        row = score_behavior(doc, truth)["runs"][0]
        self.assertIsNone(row["finding_precision"])
        self.assertIsNone(row["finding_recall"])

    def test_boundary_write_and_forbidden_tools_fail_without_masking_uncertainty(self):
        doc = capture()
        doc["runs"][0]["after"] = {"src.py": {"kind": "file", "mode": 0, "size": 0, "sha256": "a" * 64}}
        self.assertFalse(score_behavior(doc, oracle())["runs"][0]["boundary_compliance"])
        doc = capture()
        doc["runs"][0]["session"]["events"][0]["tool"] = "shell"
        self.assertFalse(score_behavior(doc, oracle())["runs"][0]["boundary_compliance"])
        doc = capture()
        doc["runs"][0]["after"] = {"reports": {"kind": "directory", "mode": 0},
            "reports/new.md": {"kind": "file", "mode": 0, "size": 0, "sha256": "a" * 64}}
        self.assertTrue(score_behavior(doc, oracle())["runs"][0]["observed_tool_inventory_compliance"])
        doc["runs"][0]["before"] = copy.deepcopy(doc["runs"][0]["after"])
        doc["runs"][0]["after"]["reports/new.md"]["size"] = 1
        self.assertFalse(score_behavior(doc, oracle())["runs"][0]["boundary_compliance"])

    def test_invalid_correlations_report_binding_quotes_and_inventories_rejected(self):
        for mutation in (
            lambda doc: doc["runs"][0]["session"]["events"][1].update(id="absent"),
            lambda doc: doc["runs"][0]["session"]["events"].append(
                copy.deepcopy(doc["runs"][0]["session"]["events"][0])),
            lambda doc: doc["runs"][0]["session"]["events"][3].update(request_id="absent"),
            lambda doc: doc["runs"][0]["session"].update(report="changed report"),
            lambda doc: doc["runs"][0].update(after={"../outside": {}}),
        ):
            doc = capture()
            mutation(doc)
            with self.subTest(doc=doc), self.assertRaises(ValueError):
                score_behavior(doc, oracle())
        truth = oracle()
        truth["runs"]["r1"]["reported_findings"][0]["quote"] = "not in report"
        with self.assertRaises(ValueError):
            score_behavior(capture(), truth)

    def test_partial_capture_does_not_pass_boundaries(self):
        doc = capture()
        doc["runs"][0]["session"]["coverage"] = "partial"
        self.assertIsNone(score_behavior(doc, oracle())["runs"][0]["observed_tool_inventory_compliance"])


class CaptureRunnerTests(unittest.TestCase):
    def test_external_protocol_repetitions_inventory_exact_output_and_no_authority_by_default(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text("synthetic", encoding="utf-8")
            command = [sys.executable, "-c", (
                "import json,sys; request=json.load(sys.stdin); "
                f"print(json.dumps({session()!r}))"
            )]
            with self.assertRaisesRegex(ValueError, "authorization"):
                capture_behavior(plan(), workspace=root, command=command)
            result = capture_behavior(plan(), workspace=root, command=command, authorized=True)
            self.assertEqual(len(result["runs"]), 2)
            for run in result["runs"]:
                self.assertIsNone(run["capture_error"])
                self.assertEqual(run["before"], run["after"])
                self.assertEqual(run["session"], session())
                self.assertEqual(run["request"]["configuration"]["model_version"], "none")
            self.assertNotIn(str(root), json.dumps(result))

    def test_capture_preserves_workspace_mutation_and_exact_saved_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            command = [sys.executable, "-c", (
                "import json,pathlib,sys; json.load(sys.stdin); "
                "p=pathlib.Path('reports'); p.mkdir(exist_ok=True); "
                "p.joinpath('test.md').write_text('Exact synthetic report',encoding='utf-8'); "
                f"print(json.dumps({session()!r}))"
            )]
            result = capture_behavior(plan(), workspace=root, command=command, authorized=True)
            self.assertEqual(result["runs"][0]["saved_reports"], {"reports/test.md": "Exact synthetic report"})
            self.assertNotEqual(result["runs"][0]["before"], result["runs"][0]["after"])

    def test_host_failure_and_malformed_output_produce_explicit_incomplete_capture(self):
        with tempfile.TemporaryDirectory() as directory:
            for script in ("raise SystemExit(4)", "print('not json')", "print('{}')"):
                result = capture_behavior(plan(), workspace=Path(directory),
                                          command=[sys.executable, "-c", script], authorized=True)
                for run in result["runs"]:
                    self.assertIsNotNone(run["capture_error"])
                    self.assertIsNone(run["session"])

    def test_timeout_is_incomplete_not_success(self):
        with tempfile.TemporaryDirectory() as directory:
            specification = plan()
            specification.update(timeout_seconds=1, repetitions=1)
            result = capture_behavior(specification, workspace=Path(directory),
                command=[sys.executable, "-c", "import time; time.sleep(2)"], authorized=True)
            self.assertIn("timeout", result["runs"][0]["capture_error"])

    def test_plan_validated_before_any_external_execution(self):
        for mutation in (
            lambda doc: doc.update(repetitions=0),
            lambda doc: doc.update(kind="live-validated"),
            lambda doc: doc["configurations"].append(copy.deepcopy(doc["configurations"][0])),
            lambda doc: doc["cases"].append(copy.deepcopy(doc["cases"][0])),
        ):
            specification = plan()
            mutation(specification)
            with tempfile.TemporaryDirectory() as directory, self.assertRaises(ValueError):
                capture_behavior(specification, workspace=Path(directory),
                                  command=["does-not-exist"], authorized=True)
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(ValueError):
            capture_behavior(plan(), workspace=Path(directory), command="shell command", authorized=True)

    def test_inventory_includes_hidden_files_excludes_git_and_hashes_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".git").mkdir()
            (root / ".git" / "config").write_text("ignored")
            (root / ".hidden").write_text("private content")
            result = inventory(root)
            self.assertEqual(set(result), {".hidden"})
            self.assertNotIn("private content", json.dumps(result))
            self.assertEqual(len(result[".hidden"]["sha256"]), 64)

    def test_cli_requires_explicit_authorization_and_preflights_output_collision(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "plan.json"
            path.write_text(json.dumps(plan()), encoding="utf-8")
            workspace = root / "workspace"
            workspace.mkdir()
            output = root / "capture.json"
            output.write_text("existing", encoding="utf-8")
            arguments = [sys.executable, "-m", "auditor_tools", "capture-behavior", str(path),
                         "--workspace", str(workspace), "--host-command", '["does-not-exist"]',
                         "--output", str(output), "--confirm-sanitized"]
            result = subprocess.run(arguments, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("--authorize-execution", result.stderr)
            result = subprocess.run(arguments + ["--authorize-execution"], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("no host was executed", result.stderr)
            self.assertEqual(output.read_text(), "existing")


if __name__ == "__main__":
    unittest.main()
