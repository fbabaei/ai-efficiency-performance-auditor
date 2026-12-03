import json
from pathlib import Path
import subprocess
import sys
import unittest

from auditor_tools.live import live_feedback


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "advanced" / "live-execution.json"


class LiveFeedbackTests(unittest.TestCase):
    def setUp(self) -> None:
        self.payload = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def test_selected_run_and_ranked_evidence(self) -> None:
        other = dict(self.payload["records"][2], run_id="other", cancel_ns=10)
        self.payload["records"].append(other)

        result = live_feedback(self.payload, run_id="run-1")

        self.assertEqual(result["observed_records"], 3)
        deadline, retries = result["findings"]
        self.assertEqual(deadline["kind"], "after-deadline")
        self.assertEqual(deadline["coverage"], "partial")
        self.assertEqual(deadline["evidence"], [{"attempt_id": "a3", "evidence_ref": "e3"}])
        self.assertEqual(retries["kind"], "repeated-retries")
        self.assertEqual(retries["observed_attempts"], 2)
        self.assertEqual([row["evidence_ref"] for row in retries["evidence"]], ["e2", "e3"])

    def test_no_inference_from_unverified_clocks_layers_or_nested_attempts(self) -> None:
        first, second, third = self.payload["records"]
        first.update(deadline_ns=10)  # Starts exactly at the marker.
        second.update(deadline_ns=15, clock_domain=None)
        third.update(layer="transport", deadline_ns=None)
        self.payload["records"].extend([
            dict(first, attempt_id="wrapper", start_ns=20, cancel_ns=1),
            dict(second, attempt_id="child", parent_attempt_id="wrapper", clock_domain="clock-1"),
        ])

        self.assertEqual(live_feedback(self.payload, run_id="run-1")["findings"], [])
        with self.assertRaisesRegex(ValueError, "selected run_id not found"):
            live_feedback(self.payload, run_id="missing")

    def test_findings_and_evidence_are_bounded(self) -> None:
        record = self.payload["records"][0]
        self.payload["records"].extend(
            dict(record, layer=f"layer{layer}", attempt_id=f"a{attempt}",
                 evidence_ref=f"e{layer}-{attempt}", cancel_ns=1)
            for layer in range(4) for attempt in range(4)
        )

        result = live_feedback(self.payload, run_id="run-1")

        self.assertEqual([item["layer"] for item in result["findings"]], ["layer0", "layer1", "layer2"])
        self.assertEqual(result["additional_findings"], 3)
        self.assertEqual(result["findings"][0]["observed_attempts"], 4)
        self.assertEqual(len(result["findings"][0]["evidence"]), 3)

    def test_cli_requires_confirmation_and_returns_advisory_output(self) -> None:
        command = [sys.executable, "-m", "auditor_tools", "live-feedback",
                   str(EXAMPLE), "--run-id", "run-1"]
        rejected = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("--confirm-sanitized", rejected.stderr)
        self.assertEqual(rejected.stdout, "")

        accepted = subprocess.run(
            command + ["--confirm-sanitized"], cwd=ROOT, capture_output=True, text=True,
        )
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        result = json.loads(accepted.stdout)
        self.assertEqual(result["schema"], "auditor-live-feedback/1")
        self.assertEqual(len(result["findings"]), 2)
