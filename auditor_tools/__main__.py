"""Offline import and gate CLI. No network, telemetry collection or workloads."""

import argparse
import json
from pathlib import Path

from auditor_tools.budgets import evaluate_budgets
from auditor_tools.contracts import load_json
from auditor_tools.otlp import normalize_otlp
from auditor_tools.execution import normalize_execution, normalize_otlp_v2
from auditor_tools.orchestration import analyze_orchestration
from auditor_tools.paired import compare_paired
from auditor_tools.findings import finding_records, match_findings
from auditor_tools.serving import review_serving
from auditor_tools.behavior import capture_behavior, score_behavior
from auditor_tools.live import live_feedback


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    importer = commands.add_parser("import-otlp", help="import one already-sanitized OTLP JSON export")
    importer.add_argument("input", type=Path)
    importer.add_argument("--confirm-sanitized", action="store_true", required=True)
    importer.add_argument("--source-id", default="input-1")
    importer.add_argument("--adapter-version", choices=("1", "2"), default="1")
    importer.add_argument("--output", type=Path, help="new output file; existing files are never overwritten")
    gate = commands.add_parser("gate", help="evaluate approved budgets over supplied measurements")
    gate.add_argument("candidate", type=Path)
    gate.add_argument("--budgets", type=Path, required=True)
    gate.add_argument("--baseline", type=Path)
    gate.add_argument("--confirm-comparable", action="store_true")
    gate.add_argument("--output", type=Path, help="new output file; existing files are never overwritten")
    for name in ("import-execution", "analyze-orchestration", "review-serving", "finding-records"):
        command = commands.add_parser(name, help="offline review of explicitly supplied sanitized evidence")
        command.add_argument("input", type=Path)
        command.add_argument("--confirm-sanitized", action="store_true", required=True)
        command.add_argument("--output", type=Path)
    live = commands.add_parser("live-feedback", help="advisory feedback on one completed local run")
    live.add_argument("input", type=Path, help="sanitized auditor-execution/1 export")
    live.add_argument("--run-id", required=True)
    live.add_argument("--confirm-sanitized", action="store_true", required=True)
    live.add_argument("--output", type=Path)
    comparison = commands.add_parser("compare-paired", help="statistical paired comparison, separate from gate")
    comparison.add_argument("baseline", type=Path)
    comparison.add_argument("candidate", type=Path)
    comparison.add_argument("--policy", type=Path, required=True)
    comparison.add_argument("--confirm-sanitized", action="store_true", required=True)
    comparison.add_argument("--output", type=Path)
    history = commands.add_parser("match-findings", help="match stable external finding records")
    history.add_argument("baseline", type=Path)
    history.add_argument("candidate", type=Path)
    history.add_argument("--confirm-sanitized", action="store_true", required=True)
    history.add_argument("--output", type=Path)
    scorer = commands.add_parser("score-behavior", help="score supplied captures with independent exact-report annotations")
    scorer.add_argument("input", type=Path)
    scorer.add_argument("--oracle", type=Path, required=True)
    scorer.add_argument("--confirm-sanitized", action="store_true", required=True)
    scorer.add_argument("--output", type=Path)
    runner = commands.add_parser("capture-behavior", help="EXTERNAL execution, never callable by the auditor")
    runner.add_argument("input", type=Path, help="explicit repetition/configuration plan")
    runner.add_argument("--workspace", type=Path, required=True)
    runner.add_argument("--host-command", required=True, help="JSON argument array; no shell, adapter on stdin/stdout")
    runner.add_argument("--authorize-execution", action="store_true", required=True)
    runner.add_argument("--confirm-sanitized", action="store_true", required=True)
    runner.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "import-otlp":
            adapter = normalize_otlp if args.adapter_version == "1" else normalize_otlp_v2
            result = adapter(load_json(args.input), source_id=args.source_id)
            exit_code = 0
        elif args.command == "gate":
            if args.confirm_comparable and args.baseline is None:
                raise ValueError("--confirm-comparable requires --baseline")
            result = evaluate_budgets(
                load_json(args.candidate), load_json(args.budgets),
                load_json(args.baseline) if args.baseline is not None else None,
                comparable=args.confirm_comparable,
            )
            exit_code = {"pass": 0, "fail": 1, "inconclusive": 3}[result["status"]]
        else:
            if args.command == "compare-paired":
                result = compare_paired(load_json(args.baseline), load_json(args.candidate), load_json(args.policy))
            elif args.command == "match-findings":
                result = match_findings(load_json(args.baseline), load_json(args.candidate))
            elif args.command == "score-behavior":
                result = score_behavior(load_json(args.input), load_json(args.oracle))
            elif args.command == "live-feedback":
                result = live_feedback(load_json(args.input), run_id=args.run_id)
            elif args.command == "capture-behavior":
                if args.output.exists() or args.output.is_symlink():
                    raise ValueError("capture output already exists; no host was executed")
                output = args.output.resolve()
                if output.is_relative_to(args.workspace.resolve()):
                    raise ValueError("capture output must be outside the inventoried workspace")
                if not output.parent.is_dir():
                    raise ValueError("capture output parent directory must exist")
                result = capture_behavior(
                    load_json(args.input), workspace=args.workspace,
                    command=json.loads(args.host_command), authorized=args.authorize_execution,
                )
            else:
                operation = {
                    "import-execution": normalize_execution,
                    "analyze-orchestration": analyze_orchestration,
                    "review-serving": review_serving, "finding-records": finding_records,
                }[args.command]
                result = operation(load_json(args.input))
            exit_code = {"pass": 0, "fail": 1, "inconclusive": 3}.get(result.get("status"), 0)
            if args.command == "capture-behavior" and any(
                run["session"] is None or run["session"]["coverage"] != "complete"
                for run in result["runs"]
            ):
                exit_code = 3
        content = json.dumps(result, indent=2, allow_nan=False) + "\n"
        if args.output is not None:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(content)
        else:
            print(content, end="")
    except (OSError, UnicodeError, ValueError, OverflowError, RecursionError) as error:
        parser.exit(2, f"Offline tool error: {error}\n")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
