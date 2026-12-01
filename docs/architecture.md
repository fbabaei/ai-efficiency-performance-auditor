# Auditor architecture

The auditor runs in Copilot Chat. Developers and CI run companion tools
separately and can supply their sanitized results as audit evidence.

Select a component to jump to its details when your Mermaid viewer supports
node links. If it doesn't, use the links below the diagram.

```mermaid
---
config:
  htmlLabels: false
  theme: base
  themeVariables:
    fontFamily: "Arial, sans-serif"
    fontSize: "16px"
    lineColor: "#64748b"
    edgeLabelBackground: "#ffffff"
  flowchart:
    nodeSpacing: 28
    rankSpacing: 38
    curve: monotoneX
---
flowchart LR
    Entry(["Start in Copilot Chat"]) --> Core["AI Efficiency &<br/>Performance Auditor"]
    Evidence["Scoped evidence"] --> Core
    Skills["Optional review skills"] --> Core
    Core --> Reports(["Chat verdict<br/>or audit reports"])
    Offline["Separate developer<br/>and CI tools"] -.->|User supplies results| Evidence

    classDef input fill:#eaf2ff,stroke:#5480ba,color:#102a43,stroke-width:1.5px
    classDef core fill:#17365d,stroke:#17365d,color:#ffffff,stroke-width:2px,font-weight:bold
    classDef output fill:#e7f6ef,stroke:#387b63,color:#144435,stroke-width:1.5px
    classDef external fill:#f1f5f9,stroke:#64748b,color:#334155,stroke-dasharray:4 3
    class Entry,Evidence,Skills input
    class Core core
    class Reports output
    class Offline external

    click Entry href "#audit-entry-points" "Audit entry point details" _self
    click Core href "#core-auditor" "Core auditor details" _self
    click Evidence href "#evidence-and-scope" "Evidence and scope details" _self
    click Skills href "#optional-review-skills" "Optional review skill details" _self
    click Reports href "#reports-and-triage" "Report and triage details" _self
    click Offline href "#separate-tooling" "Offline tooling details" _self
```

[Audit entry points](#audit-entry-points) · [Core auditor](#core-auditor) ·
[Evidence and scope](#evidence-and-scope) · [Optional review skills](#optional-review-skills) ·
[Reports and triage](#reports-and-triage) · [Separate tooling](#separate-tooling)

For the full set of connections, see the [detailed Mermaid source](architecture.mmd).

<!-- After editing the overview, render this Mermaid block with `mmdc -b white -s 2` and refresh `images/auditor-architecture-overview.png`. -->

## Audit entry points

The user selects the auditor in Copilot Chat and submits a request. The
[VS Code prompt picker](prompt-picker.md#start-a-guided-audit) can fill in
selected paths in an editable draft; it does not send the draft or run the audit.
The [bootstrap setup](quick-start.md#interactive-setup-for-github-copilot-chat)
installs the agent and can prepare a draft without the extension.

## Core auditor

The [agent profile](../.github/agents/ai-efficiency-performance-auditor.agent.md)
sets the workflow, evidence rules, budgets, and permitted tools. The auditor
maps AI and tool calls, distinguishes static findings from observed usage,
and recommends changes and ways to validate them. It does not execute
workloads or call application tools. See [how it works](agent-guide.md#how-it-works).

## Evidence and scope

The audit request defines the flow and evidence to inspect. The auditor reads
only in scope and checks runtime files for sanitization eligibility before
reading their payloads. Missing evidence stays unknown; a code finding alone
does not establish measured savings. See
[scope](agent-guide.md#1-establish-scope) and
[trace measurement](agent-guide.md#3-measure-existing-traces).

## Optional review skills

Skills add checklists to the same auditor session when explicitly requested.
They share the core read budget and evidence rules; they are not executable
plugins or a way to grant more permissions. See the
[optional reviews](agent-guide.md#optional-advisory-reviews) and
[prompt catalog](usage-prompts.md#choose-your-goal).

## Reports and triage

A completed full audit produces a detailed report and Executive Summary.
Saved Markdown files must be new and verified by read-back; preview requires
explicit consent. If saving is unavailable, the auditor returns the report
in Chat. Opt-in quick source triage returns a brief, cited verdict in Chat
without writing files. See [report contents](agent-guide.md#report-contents)
and [write-scope limits](host-write-scopes.md).

## Separate tooling

Developers and CI can run the
[offline CLI](offline-tooling.md) and its [advanced commands](advanced-offline-tooling.md)
on supplied sanitized data. Behavior capture requires a separately authorized,
trusted host adapter. The auditor does not invoke those commands; it can
review named outputs only when they are eligible and in scope.
