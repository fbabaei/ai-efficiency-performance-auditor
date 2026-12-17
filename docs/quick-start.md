# Quick start: AI Efficiency & Performance Auditor

Think of this agent as a **reviewer for your AI application**. It looks for
unnecessary AI/tool calls, repeated work and performance risks, then explains
what to improve and why. It recommends changes; it does not implement them.

## Choose an audit

Choose based on the evidence you have and the result you need:

| What you have or need | Choose | Bring |
|---|---|---|
| One code path and a quick answer | [Quick source triage](#run-quick-source-triage) | The file where one AI request starts. No trace needed; findings stay in Chat. |
| One completed run and quick feedback | [Live Companion](#live-companion-feedback-after-a-local-run) | The run ID and sanitized feedback for that run. |
| Broader coverage, a baseline, or shareable reports | [Full source-only audit](#full-source-only-audit) | One flow and its entry point. Start with source; request a trace-based review separately if you have eligible sanitized evidence and need runtime measurements. |
| An access, cache, citation, or approval concern | [Security controls review](#review-security-controls) | One named control or code path and any sanitized design notes or existing test results. |

In VS Code, use the [prompt picker](#vs-code-prompt-picker) to select your
prompt instead of copying it. The linked examples also work without the picker.

You don't need to run the Live Companion before a full audit. If a concern
from one run repeats or needs broader investigation, bring it to the full
Auditor. For source triage, you need VS Code with Copilot custom-agent support,
but no traces, Python, Microsoft 365 Copilot, or optional skills.

## Interactive setup for GitHub Copilot Chat

The setup script runs in a local terminal, not on GitHub.com, in GitHub
Desktop, or in the GitHub mobile app. The audit runs in Copilot Chat in VS Code
with GitHub Copilot and custom-agent support enabled.

There are two folders: the **Auditor checkout**, where you get the installer
and optional extension, and the **application checkout**, which contains the
code you want to review. Open the application checkout in VS Code when you
run an audit.

1. If the auditor is already installed in your application checkout, skip to
   [VS Code prompt picker](#vs-code-prompt-picker). Otherwise, run the
   [interactive bootstrap](../README.md#one-command-bootstrap-for-new-users-auto-shell).
   From a full auditor checkout, use `.\scripts\bootstrap-auditor.cmd -Interactive`
   on Windows or `bash ./scripts/bootstrap-auditor.sh --interactive` on macOS/Linux.
2. Select your application checkout or enter its Git URL. Press **Enter** for
   **Find unnecessary AI work (source only)**. Enter the path to the file where
   one AI request starts, relative to the application checkout (for example,
   `src/app.py`). You do not need traces or optional skills.
3. Setup installs the agent and prepares `COPILOT-AUDIT-PROMPT.txt`. It does
   not send the prompt or run an audit. The generated draft is for a **full
   source-only audit**, not Quick source triage. Choose triage in the picker
   or use the manual prompt below.

Prefer not to use the script? [Install the base agent manually](#manual-installation)
instead.

## VS Code prompt picker

1. Install the separate [VS Code prompt picker](prompt-picker.md#install).
   If you already have the updated `.vsix`, run **Extensions: Install from
   VSIX...**, select the `.vsix`, and reload the window. Installing the picker
   does not install or update either audit agent.
2. Open one local application folder in VS Code. Press `Ctrl+Shift+P`, run
   **Auditor: Start Audit**, and look for the audit menu first.
3. Choose **Quick source triage** or **Full source-only audit**. The Windows
   file picker opens next: choose the file inside your application where the
   request starts, such as a route handler or agent entry point. If you choose
   **Live Companion** instead, enter a completed run ID; it does not open a
   file picker.
4. Confirm **Insert draft**. In Copilot Chat, select **AI Efficiency &
   Performance Auditor** for either source review, or **AI Efficiency Live
   Companion** for a completed run. For Live Companion, paste the sanitized
   feedback yourself. Review the draft and any attachments, then press
   **Enter** to send. Cancel if you want to keep your current Chat draft.

If a file dialog opens before the audit menu, press `Esc`, run **Developer:
Reload Window**, and try **Auditor: Start Audit** again. If the menu still
doesn't match, reinstall the updated VSIX or use the manual prompts on this page.

Already know the template you want? Use **Auditor: Insert Prompt** and search
by goal or name, such as `/audit-start`. The picker inserts editable text;
it doesn't select the agent, install skills, attach evidence, or send messages.

## Run Quick source triage

Open the **application checkout** in VS Code and select **AI Efficiency &
Performance Auditor** in Copilot Chat. If the agent does not appear, reload the
window and check that its definition is in `.github/agents/` in that checkout.
Use **Auditor: Start Audit > Quick source triage** and pick the file where one
AI request begins. Without the picker, replace `src/app.py` with the path
relative to your application checkout, then send:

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

Use **Auditor: Start Audit > Live Companion** and enter `run-1`. Without the
picker, type “Review `run-1` using the sanitized feedback below and suggest
one next step per observation.” Either way, paste the JSON output below the
prompt before sending it.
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

Use **Auditor: Start Audit > Full source-only audit** and choose the
entry-point file. Without the picker, use `COPILOT-AUDIT-PROMPT.txt` if the
bootstrap generated it. If you don't have a generated draft, use this prompt:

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

### Specialist reviews

Skills are optional checklists for the reviewer. Install and explicitly
request only the ones you need.

#### Review security controls

Use this opt-in review to check how the application protects a specific flow.
It is not a vulnerability scanner or penetration test, and it is not run by
the default efficiency audit.

1. Install or update the [main Auditor profile](#manual-installation). Copy the
   whole [security-controls-review directory](../.github/skills/security-controls-review/)
   from the Auditor checkout to `.github/skills/security-controls-review/`
   in the application checkout. Verify that `SKILL.md` is inside that directory.
2. Select **AI Efficiency & Performance Auditor** in Copilot Chat, not Live
   Companion. Type the request directly in Chat; you don't need the picker.
3. Name one control or code path and include relevant sanitized design notes
   or existing test results if available. Remove credentials, private payloads,
   and restricted identifiers before sharing. If you reference an evidence
   file, identify the exact path and confirm it is sanitized in Chat.

For example:

```text
Use security-controls-review on our support assistant's cache and citation path.
Use only this sanitized design excerpt and the existing test evidence below.
Check whether cached answers and citations respect current caller permissions.
For each control, give the status, evidence, impact, and the smallest mitigation
or next piece of evidence needed. Return the review in Chat only.
Do not run commands, scan systems, replay requests, or create report files.
```

The review can also cover identity at each source, whether retrieved content
can influence permissions or actions, and whether required write approvals are
enforced. Read the statuses as follows:

| Status | Meaning |
|---|---|
| **Confirmed issue** | Supplied evidence shows a control defect or an observed failure. A design defect alone does not prove a disclosure occurred. |
| **Potential risk** | A concrete path exists, but its enforcement or outcome is uncertain. Example: the design shows cache hits but not whether access is rechecked. |
| **Not verified** | There is too little evidence to assess the control. This is not a pass. |
| **Supported** | The evidence supports the control for the reviewed scope only. |

A security-only review stays in Chat. To include it in a full audit, add
“Also use `security-controls-review` for the cache and citation path” to your
audit request. The reports keep security conclusions separate from ranked
efficiency findings. If the skill is missing, install it before relying on
security-review coverage. No confirmed issue is not security clearance.

#### Other optional reviews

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
