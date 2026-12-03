# Quick start: AI Efficiency & Performance Auditor

Think of this agent as a **reviewer for your AI application**. It looks for
unnecessary AI/tool calls, repeated work and performance risks, then explains
what to improve and why. It recommends changes; it does not implement them.

**Start with Quick source triage on one flow.** You need VS Code with GitHub
Copilot enabled and custom-agent support. You do not need traces, Python, Scout,
Microsoft 365 Copilot, or optional skills.

Already have a local run to review? Try the
[Live Companion](#live-companion-feedback-after-a-local-run) for quick feedback
instead of a full audit.

## Interactive setup for GitHub Copilot Chat

The setup script runs in a local terminal, not on GitHub.com, in GitHub
Desktop, or in the GitHub mobile app. The audit runs in Copilot Chat in VS Code
with GitHub Copilot and custom-agent support enabled.

1. If the auditor is already installed in your application checkout, skip to
   [Run Quick source triage](#run-quick-source-triage). Otherwise, run the
   [interactive bootstrap](../README.md#one-command-bootstrap-for-new-users-auto-shell).
   From a full auditor checkout, use `.\scripts\bootstrap-auditor.cmd -Interactive`
   on Windows or `bash ./scripts/bootstrap-auditor.sh --interactive` on macOS/Linux.
2. Select your application checkout or enter its Git URL. Press **Enter** for
   **Find unnecessary AI work (source only)**. Enter the path to the file where
   one AI request starts, relative to the application checkout (for example,
   `src/app.py`). You do not need traces or optional skills.
3. Setup installs the agent and prepares `COPILOT-AUDIT-PROMPT.txt`. It does
   not send the prompt or run an audit. The generated draft is for a **full
   source-only audit**, not Quick source triage. Use the Chat prompt below
   for triage instead.

Prefer not to use the script? [Install the base agent manually](#manual-installation)
instead.

## Run Quick source triage

Open the **application checkout** in VS Code and select **AI Efficiency &
Performance Auditor** in Copilot Chat. If the agent does not appear, reload the
window and check that its definition is in `.github/agents/` in that checkout.
Pick one file where an AI request begins. Replace `src/app.py` below with the
path to that file relative to your application checkout, then send:

```text
Use Quick source triage starting at src/app.py.
Review only this flow and its necessary direct dependencies.
Return the findings in Chat. Do not read traces, run commands, or create reports.
```

## Read your first result

Expect up to three cited findings in Chat, a note on what was not reviewed,
and one recommended next step. There are no report files. Follow the cited
locations and check what would need to stay true if you made the change.
**A finding identifies an opportunity, not measured savings.** Check any
change against representative workloads and output quality before claiming
an improvement.

If you want broader coverage or reports to share, run a
[full source-only audit](#full-source-only-audit).

## Optional paths

### Live Companion: feedback after a local run

The companion is a separate, opt-in VS Code agent. It reviews one completed
run when you ask; it doesn't monitor your editor or create reports.

1. Copy the [Live Companion agent definition](../.github/agents/ai-efficiency-live-companion.agent.md)
   into `.github/agents/` in your **application checkout**. The full auditor's
   bootstrap doesn't install it.
2. Open the application checkout in VS Code and select **AI Efficiency Live
   Companion** in the Copilot Chat agent picker. If it isn't listed, verify
   the file location and run **Developer: Reload Window**.
3. From the **auditor checkout** root, run the sample below with Python 3.10+.
   For a real run, replace the sample path and run ID with those from your
   sanitized `auditor-execution/1` export.

```powershell
python -m auditor_tools live-feedback .\examples\advanced\live-execution.json --run-id run-1 --confirm-sanitized
```

In Copilot Chat, send “Review `run-1` using the sanitized feedback below and
suggest one next step per observation,” with the JSON output pasted below it.
Expect up to three observations, such as repeated retries or an attempt that
started after its deadline. Sanitize your export before running or sharing it:
`--confirm-sanitized` does not remove sensitive data.

See the [Live Companion guide](live-companion.md) for what the feedback means
and how to use it after your own run.

### Manual installation

Download or clone this repository. Copy only the
[agent definition](../.github/agents/ai-efficiency-performance-auditor.agent.md)
into `.github/agents/` in the **application checkout**. Keep this guide and
other documentation out of that directory. Then follow
[Run Quick source triage](#run-quick-source-triage); opening the auditor's own
checkout does not give it access to a separate application checkout.

### Full source-only audit

If you used the bootstrap default, open `COPILOT-AUDIT-PROMPT.txt` in the
application checkout. The entry-point path is already filled in; review the
draft and send it in Copilot Chat with the auditor selected. If you don't have
a generated draft, use this prompt instead:

Choose **one flow**, such as answering a search question or processing an AI
request. Replace the placeholder below with the actual entry-point path in
your application, then paste this into Copilot Chat:

```text
Audit the AI request flow starting at <actual entry-point path>.

Use source code and configuration only. Do not read runtime traces, execute
commands, run workloads or modify application files.

Look for unnecessary tool/model calls, repeated retrieval, retry amplification
and unused results. Explain each demonstrated issue in plain language and
cite the affected code locations. Keep uncertain ideas separate from findings.

Recommend the smallest safe changes and how to validate them.
Save a detailed report and an Executive Summary under reports/ without
overwriting existing files. Ask before opening the summary preview.
```

For example, if your request handler is in `src\search.py`, substitute that
actual path. Start with a small, known flow rather than the whole application.

For a full audit, expect two Markdown files in the application's `reports/` folder:

- **Executive Summary:** read this first for priorities and next steps.
- **Detailed report:** evidence, call paths, supported measurements, findings,
  proposed changes and a validation plan.

Existing files are preserved. If the host cannot save reports, the agent should
explain that and provide the Markdown in Chat. If it cannot identify an auditable
target, it explains what is missing instead of creating a successful-looking audit.

### VS Code prompt picker

After installing the base agent, install the separate
[VS Code prompt picker](prompt-picker.md). In the Command Palette, choose
[**Auditor: Start Audit**](prompt-picker.md#start-a-guided-audit), then
**More options > Quick source triage**. Pick the entry-point file and review
the draft before sending it. For a raw template, use **Auditor: Insert Prompt**
and select a template such as `/audit-start` for the full source-only audit.
The picker does not select the agent, install skills, or send messages.

### Specialist reviews

Skills are optional checklists for the reviewer. Install and explicitly
request only the ones you need. The bootstrap's **More options** menu offers
additional workflows and Scout delivery.

For a useful next step, copy the whole
[recommendation-planning directory](../.github/skills/recommendation-planning/)
into `.github\skills\recommendation-planning\` in your application repository.
Select the same auditor agent and request:

```text
Explicitly use recommendation-planning on this existing report only:
<actual detailed audit report path>

Turn supported findings into developer handoff cards. Include the smallest
change, dependencies, safeguards, effort rationale or unknown, proposed tests
and rollback criteria. Do not inspect source to fill gaps or implement changes.
Keep reported locations and savings labeled as supplied, not reverified.
```

You do not select a separate agent for each skill. For other modules, copy their
whole directories too, including any `references\` folder, and explicitly name
the desired mode. Modules do not add execution permissions or extra audit budgets.

Use the [choose-your-goal catalog](usage-prompts.md#choose-your-goal) to find
standalone retrieval, orchestration, service, trace-only, comparison and
report-summary templates as well as the new developer-workflow modules.
Each template lists when to use it, what to install, what to provide, what to
expect and what to do next. See the [full module list](../README.md#optional-advisory-capabilities)
for installation choices.

### Offline tools

Run these tools yourself when you want calculated checks or trace import.
You need Python 3.10+ and a terminal opened at the **auditor repository root**,
not the application repository. No package installation is required.

#### Try a budget check with synthetic data

This example checks supplied before/after measurements against sample limits:

```powershell
python -m auditor_tools gate .\examples\offline\candidate.json --budgets .\examples\offline\budgets.json --baseline .\examples\offline\baseline.json --confirm-comparable
```

It prints JSON with `"status": "pass"` for the supplied example.
The costs, measurements and approvals are synthetic demonstrations, not
production recommendations or measured application savings.

| Exit code | Meaning |
|---|---|
| 0 | All approved checks pass |
| 1 | At least one supported check fails |
| 2 | Invalid input or a read/write error |
| 3 | More evidence is needed; do not treat this as a pass |

For your application, supply real per-request measurements, including failures,
and actually approved limits. A minimum task-success rate is required: lower
cost is not enough if the application stops doing its job correctly.

#### Try importing a sanitized trace

This command uses a synthetic, already-sanitized OpenTelemetry export:

```powershell
python -m auditor_tools import-otlp .\examples\offline\traces.json --confirm-sanitized
```

It prints selected metadata, not prompts or full responses. For your own files,
sanitize them **before** running the tool; the flag is your confirmation, not
an automatic privacy check. Imported spans do not automatically become
per-request budget measurements.

See [offline setup, formats and examples](offline-tooling.md) before using real
measurements, saving output or integrating the exit codes into CI.

## Report-only review in Microsoft 365 Copilot Chat

Use this separate option to summarize an existing audit report or identify gaps
in its evidence. No bootstrap is needed. Pasting a prompt into Microsoft 365
Copilot Chat does not load the repository's `.github` agent or skills, give it
access to your local checkout, or save results back to the repo.

Reference an approved report stored in SharePoint or OneDrive that you have
permission to access. Replace the placeholder with the report link or an
in-chat reference to the document:

> Use only this audit report: `<SharePoint or OneDrive report link>`.
> Summarize the key findings, recommended next steps, and missing evidence.
> Cite the report sections, attribute claims to the report rather than treating
> them as independently verified, and say if you cannot access the document.
> Do not open referenced source files or traces. Return the summary in chat.

## A simple workflow to remember

**Review one flow -> plan a safe change -> implement it yourself -> collect
approved measurements -> compare and verify.**

The auditor does not modify application code, run commands, collect telemetry
or execute benchmarks. It can create new audit reports. These are instruction
boundaries, not a filesystem sandbox; review host tool permissions.
Follow your organization's rules for private code and data: Copilot/model
processing is not guaranteed to be local-only.

The current version is an unreleased candidate. Offline tests validate selected
contracts and calculations, not guaranteed agent behavior or host compatibility.
