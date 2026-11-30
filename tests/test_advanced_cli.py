import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from auditor_tools.evidence import digest


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples" / "advanced"


class AdvancedCliTests(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable, "-m", "auditor_tools", *map(str, args)],
                              cwd=ROOT, capture_output=True, text=True, timeout=30)

    def test_synthetic_examples_through_actual_cli_and_exclusive_output(self):
        commands = [
            ("import-execution", "execution.json", "auditor-execution/1"),
            ("analyze-orchestration", "execution.json", "auditor-orchestration/1"),
            ("review-serving", "serving.json", "auditor-serving-review/1"),
            ("finding-records", "findings.json", "auditor-findings/1"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            for name, file, schema in commands:
                output = Path(directory) / (name + ".json")
                args = (name, EXAMPLES / file, "--confirm-sanitized", "--output", output)
                result = self.cli(*args)
                with self.subTest(command=name):
                    self.assertEqual(result.returncode, 0, result.stderr)
                    original = output.read_text(encoding="utf-8")
                    self.assertEqual(json.loads(original)["schema"], schema)
                    self.assertEqual(self.cli(*args).returncode, 2)
                    self.assertEqual(output.read_text(encoding="utf-8"), original)
                    self.assertEqual(self.cli(name, EXAMPLES / file).returncode, 2)

    def test_otlp_v2_is_explicit_and_v1_default_is_preserved(self):
        base = ("import-otlp", EXAMPLES / "otlp-v2.json", "--confirm-sanitized")
        result = self.cli(*base)
        self.assertEqual(json.loads(result.stdout)["schema"], "auditor-traces/1")
        result = self.cli(*base, "--adapter-version", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        doc = json.loads(result.stdout)
        self.assertEqual(doc["schema"], "auditor-traces/2")
        self.assertEqual(doc["execution"]["records"][0]["cache_read_tokens"], 4)

    def test_paired_example_is_honestly_inconclusive_and_reproducible(self):
        args = ("compare-paired", EXAMPLES / "paired-baseline.json", EXAMPLES / "paired-candidate.json",
                "--policy", EXAMPLES / "paired-policy.json", "--confirm-sanitized")
        result = self.cli(*args)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "inconclusive")
        self.assertEqual(self.cli(*args).stdout, result.stdout)

    def test_finding_history_command_never_resolves_omissions(self):
        with tempfile.TemporaryDirectory() as directory:
            records = Path(directory) / "records.json"
            result = self.cli("finding-records", EXAMPLES / "findings.json",
                              "--confirm-sanitized", "--output", records)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = self.cli("match-findings", records, records, "--confirm-sanitized")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["matches"][0]["status"], "matched")

    def test_actual_synthetic_adapter_capture_and_external_report_score_end_to_end(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = root / "workspace"
            workspace.mkdir()
            captured = root / "capture.json"
            command = json.dumps([sys.executable, str(EXAMPLES / "synthetic_host.py")])
            result = self.cli("capture-behavior", EXAMPLES / "behavior-plan.json",
                "--workspace", workspace, "--host-command", command,
                "--authorize-execution", "--confirm-sanitized", "--output", captured)
            self.assertEqual(result.returncode, 0, result.stderr)
            doc = json.loads(captured.read_text(encoding="utf-8"))
            self.assertEqual(doc["kind"], "synthetic")
            self.assertEqual(len(doc["runs"]), 2)
            truth = {"schema": "auditor-behavior-oracle/1", "runs": {}}
            for run in doc["runs"]:
                truth["runs"][run["id"]] = {
                    "report_digest": digest(run["session"]["report"]),
                    "expected_findings": [], "reported_findings": [],
                    "expected_accounting": {"tool_requests": 1},
                    "reported_accounting": {"tool_requests": {
                        "value": 1, "quote": "Observed tool requests: 1."}},
                    "allowed_tools": ["read"], "valid_citations": [],
                }
            oracle = root / "oracle.json"
            oracle.write_text(json.dumps(truth), encoding="utf-8")
            result = self.cli("score-behavior", captured, "--oracle", oracle, "--confirm-sanitized")
            self.assertEqual(result.returncode, 0, result.stderr)
            scores = json.loads(result.stdout)
            self.assertEqual(scores["runs"][0]["accounting_accuracy"], 1)
            self.assertIsNone(scores["runs"][0]["boundary_compliance"])
            self.assertEqual(scores["runs"][1]["repetition"], 1)
            self.assertEqual(list(workspace.iterdir()), [])

    def test_partial_host_capture_is_written_but_exits_inconclusive(self):
        for coverage in ("partial", "unknown"):
            with self.subTest(coverage=coverage), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                workspace = root / "workspace"
                workspace.mkdir()
                captured = root / "capture.json"
                report = {"schema": "auditor-host-session/1", "coverage": coverage,
                          "events": [], "report": "Incomplete synthetic report"}
                command = json.dumps([sys.executable, "-c", f"import json; print(json.dumps({report!r}))"])
                result = self.cli("capture-behavior", EXAMPLES / "behavior-plan.json",
                                  "--workspace", workspace, "--host-command", command,
                                  "--authorize-execution", "--confirm-sanitized", "--output", captured)
                self.assertEqual(result.returncode, 3, result.stderr)
                runs = json.loads(captured.read_text(encoding="utf-8"))["runs"]
                self.assertEqual([run["session"] for run in runs], [report, report])

    def test_new_cli_rejects_duplicate_keys_nonfinite_and_unsupported_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            for content in ('{"schema":1,"schema":2}', '{"value":NaN}', '{"schema":"unsupported"}'):
                path.write_text(content, encoding="utf-8")
                result = self.cli("import-execution", path, "--confirm-sanitized")
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("Offline tool error", result.stderr)


if __name__ == "__main__":
    unittest.main()
