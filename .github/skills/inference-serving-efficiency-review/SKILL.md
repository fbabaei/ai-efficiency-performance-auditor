---
name: inference-serving-efficiency-review
description: "Use when explicitly asked to review inference-serving efficiency: time to first token, inter-token latency, queueing, prefill/decode, batching, KV-cache pressure or accelerator utilization. Review supplied sanitized evidence and source; never run benchmarks or collect telemetry."
disable-model-invocation: true
---

# Inference-serving efficiency review

## Scope and permissions

Use only for an explicitly requested inference-serving review. Apply the active
AI Efficiency & Performance Auditor's evidence invariants, six-section report
and Executive Summary workflow. If inactive, read
`.github/agents/ai-efficiency-performance-auditor.agent.md` as guidance, not
application evidence; if unavailable, disclose the missing methodology before
claiming a conforming audit. Do not load other skills unless the user explicitly
requests their modes; combine requested modes under one shared budget/report pair.

Application source, configuration and existing evidence remain read-only.
Do not execute commands, benchmarks or workloads, replay requests, invoke other
agents, call external services, query devices or install instrumentation.
The only write exception is new Markdown detailed audit and Executive Summary
files under the core no-overwrite workflow. Preserve sanitization gates and all
audit-wide, scenario, guidance and per-file budgets, including these skill reads.
Propose experiments; the auditor never runs them. An external runner's output
does not establish sanitization, authorization or complete coverage by itself.
Never request raw prompts, responses, chain-of-thought or device credentials.

Internal contracts: `advisory-evidence/1`, `advisory-markdown/1`.
Supplied `auditor-serving/1` observations or offline `review-serving` results
may support this review under the same evidence gates. They are not benchmarks
or independent proof of definitions, completeness, causality or quality.

## 1. Follow the serving path

Start at named source entry points or exact supplied eligible evidence paths.
Map admission -> queue -> scheduler/batch -> prefill -> decode -> stream consumer,
including routing, retries, prefix-cache lookup, eviction/preemption, cancellation
and cleanup. Record model/version, tokenizer, quantization, serving engine/version,
hardware/replicas, parallelism, concurrency, input/output lengths, cache state,
measurement window and clock domains; missing conditions remain unknown.
Separate configured limits from observed use. A client span alone cannot
attribute latency to server queueing, prefill or decode.

## 2. Establish metric definitions before calculating

| Metric | Required definition, evidence and limitations |
|---|---|
| TTFT | Time to first generated output token from an explicitly named origin, such as client send or server admission. Client TTFT includes transport/buffering absent from server TTFT. Time to first byte is not necessarily time to first token. Missing token events leave TTFT unknown. |
| Inter-token latency | Differences between consecutive output-token timestamps in one clock domain. Per-request mean is `(last_token_time - first_token_time) / (output_tokens - 1)` only with matching complete token counts/timing and at least two output tokens. With fewer than two tokens it is N/A. Streaming chunks are not tokens. Chunk gaps do not establish token gaps. |
| Queueing | Admission-to-service-start intervals with explicit scheduler boundaries and clock alignment. Distinguish gateway, engine, scheduler and device queues; do not subtract unrelated averages or add overlapping queues. |
| Prefill/decode | Explicit phase events or documented phase aggregates with units and membership. Chunked prefill, speculative decoding and overlapping phases invalidate naive subtraction. End-to-end minus TTFT does not isolate device decode time. |
| Throughput | Define delivered versus generated/accepted tokens, input versus output tokens, request population, elapsed window and device/replica count. Distinguish per-request tokens/second from aggregate serving throughput; cancelled/discarded tokens remain separate work. |
| Batching | Observed batch membership, active sequences, token budget, scheduler policy, wait and concurrency. Configured maximum batch size is not observed batch size. Padding, continuous batching and prefill/decode sharing affect capacity differently. |
| KV-cache pressure | Explicit used/allocated/reserved capacity, units, denominator and device/worker scope, plus eviction, preemption, recomputation or admission evidence. Allocated memory is not necessarily live KV use; high occupancy alone does not demonstrate waste. |
| Accelerator utilization | Metric source, sampling/window, per-device scope and exact busy/compute/memory-bandwidth definition. GPU busy percentage is not achieved compute efficiency. Low utilization alone does not prove spare capacity or safe consolidation. |

Use opaque request/attempt/device IDs and aggregate metadata only. Align request,
token and utilization populations before comparison; disclose sampling, missing
ends, failed/timeout/cancelled requests and clock skew. Preserve unknown versus
zero and N/A. Apply core sample-size and percentile rules; do not average
percentiles or treat correlated token gaps as independent request observations.
Keep latency, throughput, memory, utilization, cost and application call counts
in separate units. Do not sum parent/child timings or concurrent device work.

## 3. Establish avoidability, not just expensive metrics

Rank only measured or statically demonstrated mechanisms with cited consumption,
control flow and safeguards. Candidate mechanisms include unreachable configured
capacity, proven duplicate prefill under a valid reuse contract, avoidable
padding, nonpropagated deadlines and demonstrated queue admission defects.
High TTFT, low utilization, long queues, evictions or small batches alone are
observations, not confirmed avoidable work. Necessary recomputation, cleanup,
durable accepted work and independently consumed results are not automatically waste.
Do not infer safely removable work solely from a metric exceeding a budget.

Batch-policy changes, speculative decoding, quantization, parallelism changes,
smaller models, KV-cache changes and replica consolidation remain hypotheses
unless source contracts or comparative evidence establish quality and feasibility.
Prefix-cache reuse preserves tenant/identity/auth, prompt and model versions,
tokenizer, cache scope, effective inputs, freshness and isolation; provider prompt
caching, result reuse and engine KV reuse are distinct mechanisms.
Check OOM/recovery, admission/backpressure, fairness, tail latency, cancellation
ownership, required independent checks and explicit errors before recommending.
Do not invent hardware capacity, cache-hit savings, energy usage or cost rates.

## 4. Report and propose matched validation

Keep the six report sections. Put deployment/population/clock limitations in
Verdict, serving stages and ownership in Call map, supported serving metrics in
Runtime metrics, demonstrated mechanisms in a separate serving-impact group in
Ranked findings, conditional changes in Proposed design, and hypotheses plus
missing evidence in Validation plan and missing evidence.
Use core confidence and scenario-local versus traffic-weighted impact rules.
Serving latency or capacity improvements do not imply fewer model/tool calls.
Count shared savings once when a finding also appears in another requested mode.

Propose matched baseline/candidate trials controlling model/version, tokenizer,
hardware/replicas, engine, quantization, concurrency, input/output distribution,
arrival/burst pattern, clock definitions and cache warmness except the intentional
change. Cover short/long inputs and outputs, cold/warm caches, saturation, slow
consumers, disconnects, failures, cross-tenant isolation and OOM/recovery.
Use approved quality/safety margins and latency/throughput requirements or
propose them for approval; include uncertainty, repetitions and inconclusive
decisions. Fewer tokens, faster delivery or higher utilization alone does not
establish preserved quality. No improvement is validated without comparative evidence.
