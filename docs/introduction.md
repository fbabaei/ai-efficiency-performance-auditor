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

## What the auditor looks for

Optimize **cost per successful task** and **end-to-end latency**, not just token
count. Even a short prompt can be expensive or slow if it triggers extra model
calls, database queries, and retries.

| Area | What the auditor can flag | Where to start |
|---|---|---|
| **Model and tool calls** | Redundant calls, deterministic work better handled by code or an API, and simple requests that could use a smaller model if quality holds. For example, replace a three-call search for a known record ID with one direct lookup only if it preserves authorization, freshness, and error handling. | [Orchestration efficiency](usage-prompts.md#orchestration-efficiency) |
| **Retrieval and databases** | Missing indexes for frequent queries, unnecessary fields, one query per record instead of batching, and embeddings rebuilt for unchanged content. | [Service performance](usage-prompts.md#service-performance) and [context and retrieval](usage-prompts.md#context-and-retrieval) |
| **Caching** | Expensive results that could be reused safely. For private data, check the caller's current permissions before serving a cached result and set expiration based on freshness needs. | [Retry, cache, fan-out and concurrency](agent-guide.md#retry-cache-fan-out-and-concurrency) |
| **Workflow latency** | Independent calls that could run in parallel with concurrency limits, missing deadlines or retry limits, and indexing or report generation that could move off the request path if background execution preserves reliability. | [Orchestration efficiency](usage-prompts.md#orchestration-efficiency) and [service performance](usage-prompts.md#service-performance) |
| **Infrastructure and telemetry** | Application-side resource bottlenecks and gaps in telemetry, including collection overhead and retention safeguards. Compute and database sizing, autoscaling, cross-region traffic, and audit-record retention policy are not dedicated audit areas. | [Service-performance review](agent-guide.md#optional-service-performance-review) and [observability readiness](agent-guide.md#observability-readiness) |

Start with one high-volume workflow. Use comparable, sanitized measurements
to establish a baseline for [cost per successful task and p95 end-to-end
latency](offline-tooling.md#policy-auditor-budgets1), alongside task success or
answer quality. Count spend on failed requests in the cost numerator; measure
latency as elapsed time rather than adding up parallel calls. Address the step
that contributes most to cost or delay, then [compare the baseline and the
change](agent-guide.md#baselinecandidate-comparison) to check that quality and
other required safeguards still hold.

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
