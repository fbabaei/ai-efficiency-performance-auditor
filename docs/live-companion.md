# AI Efficiency Live Companion (pilot)

The companion gives fast feedback on **one completed local run**. You choose
the run and ask for feedback in VS Code; it does not watch files, collect
telemetry, edit code, or create reports. Use the
[full auditor](agent-guide.md) for a broader review or shareable reports.

## Activate in VS Code

You need VS Code with GitHub Copilot and custom-agent support. For the local
command, you also need Python 3.10+ and a checkout containing the companion
files. No Python packages need to be installed.

1. Copy [`ai-efficiency-live-companion.agent.md`](../.github/agents/ai-efficiency-live-companion.agent.md)
   from the auditor checkout into your **application checkout**, at
   `.github/agents/ai-efficiency-live-companion.agent.md`. Create the directory
   if needed. If you're trying it in the auditor checkout itself, the file is
   already in place. The full auditor's bootstrap does not install this pilot.
2. Open the **application checkout** as your VS Code workspace. Open Copilot
   Chat and select **AI Efficiency Live Companion** in the agent picker.
   If it isn't listed, verify the filename and location, then run
   **Developer: Reload Window** from the Command Palette.
3. Send a message with evidence for one run. Selecting the agent does not
   start a review. To stop using it, select a different agent in Chat.

## Try it with sample data

From the **auditor checkout** root, run:

```powershell
python -m auditor_tools live-feedback .\examples\advanced\live-execution.json --run-id run-1 --confirm-sanitized
```

In Copilot Chat, send this prompt with the command's JSON output pasted below it:

```text
Review run-1 using only the sanitized feedback below. Give me the most
important observations and one next step for each. Do not inspect source.
```

In the sample, tool attempt `a3` (`e3`) started after its recorded deadline,
and attempts `a2` and `a3` (`e2`, `e3`) are explicitly marked retries of the same
logical call. The CLI lists two observations, but the companion presents them
as one Chat item because they share attempt `a3` in the same run and layer.
A useful next step is to check the remaining deadline before
dispatching another retry, while preserving necessary recovery. The sample
has partial coverage and no verified code location.

## Use it after your own run

1. Run your application normally and export sanitized
   [`auditor-execution/1` evidence](advanced-offline-tooling.md#explicit-execution-metadata-and-otlp-v2).
   The companion does not create exports or convert arbitrary application logs.
2. From the auditor checkout, rerun the sample command with the exact path to
   your export and the run ID from the export. If the check belongs in your
   local workflow, add it after your existing sanitized export step.
3. Paste the result into the selected companion. For source citations, name
   a narrow scope such as `src/retrieval.py` in your application workspace.
   Alternatively, name one artifact and explicitly confirm in Chat that the
   exact file is sanitized before asking the agent to read it.

Review the evidence before sharing it with Chat. Remove credentials, private
payloads, and sensitive identifiers upstream. `--confirm-sanitized` records
your confirmation; it does not scan or sanitize the input.

## How it works

The local command uses explicit attempt metadata to surface starts strictly
after a recorded cancellation or deadline, and two or more explicitly marked
retries for the same logical call at the same layer. It does not infer duplicate
calls from names or timings. The Chat companion can assess repeated reads when
you supply an established equivalence key, distinct execution evidence, and
source that shows reuse would preserve correctness and authorization.

The command returns up to three observations and up to three evidence references
per observation, prioritizing post-cancellation starts, post-deadline starts,
then repeated retries. These signals can overlap; do not add their counts.
Coverage and missing evidence matter: a delayed start may be required cleanup,
a retry may be necessary recovery, and no findings does not mean a clean run.
This is advisory, not a gate: valid input exits `0` with or without findings;
invalid input exits `2`. Output goes to stdout unless `--output` names a new
file. No telemetry is collected or sent by the command.

The Chat agent turns the evidence into at most three items: **what happened**,
**where** (run, layer, record IDs, and a source location if verified), and
**what to try**. It reports observations, not proof of waste or measured savings.
