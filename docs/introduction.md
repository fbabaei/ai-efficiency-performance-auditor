# Introducing the AI Efficiency & Performance Auditor

**Find where your AI application does unnecessary work and what you can safely change.**

AI applications can spend tokens, time, and money on repeated retrieval,
oversized prompts, redundant model calls, excessive retries, or results that
never get used. The **AI Efficiency & Performance Auditor** helps engineering
teams find these patterns, see the evidence, and prioritize improvements
without compromising answer quality, citations, freshness, or authorization.

## What it offers

| Feature | Benefit |
|---|---|
| **Quick source triage** | Start with one entry-point file. Get up to three cited findings, a clear account of what wasn't reviewed, and one recommended next step in Copilot Chat. No traces or report files are required. |
| **Full audit** | Get a detailed technical report and a concise Executive Summary. Findings point to relevant code or trace evidence and explain what to change and how to validate it. |
| **Token, latency, and cost analysis** | Use existing sanitized telemetry to assess observed usage and performance. If applicable pricing or billing data is available, distinguish estimated costs from actual spend. |
| **Focused reviews** | Compare before-and-after audits, assess a proposed change, or identify gaps in what your team measures without starting a broad audit. |

## What makes the recommendations useful

The auditor distinguishes **what the code shows**, **what runtime data confirms**,
and **what still needs testing**. A source-only finding can show that a flow
repeats work; it can't tell you how often that happens in production or how much
the fix will save. The auditor recommends changes and validation steps. It
doesn't run workloads or modify application code.

## How it fits together

[![Auditor architecture: a Copilot Chat request, scoped evidence, and optional skills feed the auditor, which returns a Chat verdict or audit reports. Separate developer and CI tools contribute only results the user supplies.](images/auditor-architecture-overview.png)](architecture.md)

Open the [architecture overview](architecture.md) to explore each component.

## Get started

Follow the [quick-start guide](quick-start.md) to install the auditor in your
application repository. Open that repository in VS Code, select **AI Efficiency
& Performance Auditor** in GitHub Copilot Chat, and ask for **source triage** on
one flow. If you have the [optional prompt picker](prompt-picker.md) installed,
choose **Auditor: Start Audit**, then **More options**, then **Quick source
triage**. Pick the entry-point file and review the draft before sending it.

[Project repository](https://github.com/fbabaei/ai-efficiency-performance-auditor)
