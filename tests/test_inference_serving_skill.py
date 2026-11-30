import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".github" / "skills" / "inference-serving-efficiency-review" / "SKILL.md"


class InferenceServingSkillTests(unittest.TestCase):
    """Declaration checks, not evidence that a model follows the serving skill."""

    def setUp(self) -> None:
        self.text = SKILL.read_text(encoding="utf-8")
        self.body = " ".join(self.text.split())

    def test_mode_is_explicit_and_preserves_auditor_boundaries(self) -> None:
        header, _ = self.text[4:].split("\n---\n", 1)
        self.assertIn("name: inference-serving-efficiency-review", header.splitlines())
        self.assertIn("disable-model-invocation: true", header.splitlines())
        description = next(
            line.removeprefix("description: ") for line in header.splitlines()
            if line.startswith("description: ")
        )
        self.assertIn("explicitly asked", json.loads(description))
        self.assertNotIn("tools:", header)
        self.assertLessEqual(len(self.text.splitlines()), 130)
        for rule in (
            "read-only", "Do not execute commands", "invoke other agents",
            "call external services", "only write exception", "no-overwrite",
            "sanitization gates", "per-file budgets", "auditor never runs them",
            "one shared budget/report pair",
        ):
            with self.subTest(rule=rule):
                self.assertIn(rule, self.body)

    def test_metric_contracts_distinguish_tokens_layers_and_unknowns(self) -> None:
        for rule in (
            "(last_token_time - first_token_time) / (output_tokens - 1)",
            "With fewer than two tokens it is N/A",
            "Streaming chunks are not tokens",
            "Time to first byte is not necessarily time to first token",
            "do not subtract unrelated averages",
            "do not average percentiles",
            "GPU busy percentage is not achieved compute efficiency",
            "Allocated memory is not necessarily live KV use",
            "unknown versus zero and N/A",
            "or treat correlated token gaps",
        ):
            with self.subTest(rule=rule):
                self.assertIn(rule.lower(), self.body.lower())

    def test_optimization_claims_require_mechanisms_and_matched_quality(self) -> None:
        for rule in (
            "observations, not confirmed avoidable work",
            "are not automatically waste",
            "remain hypotheses",
            "tenant/identity/auth",
            "provider prompt caching, result reuse and engine KV reuse are distinct",
            "except the intentional change",
            "approved quality/safety margins",
            "Serving latency or capacity improvements do not imply fewer model/tool calls",
            "No improvement is validated without comparative evidence",
        ):
            with self.subTest(rule=rule):
                self.assertIn(rule, self.body)


if __name__ == "__main__":
    unittest.main()
