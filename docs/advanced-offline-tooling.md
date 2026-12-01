# Advanced offline tooling and external behavior evaluation

Python 3.10+ standard library only, from this checkout. These are **developer/CI
tools, not auditor tools**. The auditor never invokes them, edits workloads,
collects telemetry, calls providers or replays requests. Existing default
`import-otlp` and point-estimate `gate` contracts remain unchanged.

All new CLI commands require `--confirm-sanitized` for every supplied input
and output-to-be-captured, including host requests/results, replies and reports.
This is operator confirmation, not automated redaction. IDs and file names must
also be non-sensitive. Ordinary metadata tools reject unsupported fields;
OTLP discards non-allowlisted fields. No raw prompts, responses or reasoning
content belongs in trace metadata. Behavior capture deliberately retains exact
sanitized content in a separately authorized evaluation artifact.

JSON input uses the existing 64 MiB limit, duplicate-key rejection and finite
number rules. Outputs use exclusive creation; parent directories must exist.
Exit codes are 0 for successful processing/pass, 1 for statistical failure,
2 for invalid input or I/O errors, and 3 for statistical inconclusive or incomplete
host capture. Behavior **scoring** exits 0 when valid scores are produced, not
when the evaluated agent passes: inspect the per-run metrics/unknowns.

## Explicit execution metadata and OTLP v2

```powershell
python -m auditor_tools import-execution .\examples\advanced\execution.json --confirm-sanitized
python -m auditor_tools analyze-orchestration .\examples\advanced\execution.json --confirm-sanitized
python -m auditor_tools import-otlp .\examples\advanced\otlp-v2.json --adapter-version 2 --confirm-sanitized
```

`auditor-execution/1` has exactly `schema`, `source_id`, `coverage`, `records`.
The source is one export namespace; merge neither sources nor sampling windows.
Coverage rows have exactly `run_id`, `layer`, `coverage`
(`complete`/`partial`/`unknown`), `dependencies_complete` (boolean).
Missing scope declarations mean unknown. These are exporter assertions, not proof.

Every record requires opaque ASCII `run_id`, `layer`, `attempt_id`,
`evidence_ref`. Identities are scoped by source/run/layer; duplicates are errors,
not deduplicated guesses. Optional fields (omitted/null means unknown):

| Fields | Meaning |
|---|---|
| `logical_call_id` | Explicit initiated-operation grouping, never inferred from names, arguments or timing |
| `parent_attempt_id` | Explicit nesting in this run/layer; not a causal dependency |
| `depends_on` | Explicit same-run/layer completed-before edges; `[]` declares no dependencies, null is unknown |
| `clock_domain` | Explicit common timebase ID; equal clocks are an exporter assertion |
| `start_ns`, `end_ns`, `deadline_ns`, `cancel_ns` | Nonnegative integer ticks/nanoseconds on that record's clock; decimal strings accepted, zero is valid |
| `status` | `ok`, `error`, `cancelled`, `unknown`; not a task-quality grade |
| `retry_reason` | Explicit `timeout`, `rate_limit`, `transient`, `validation`, `fallback`, `other` |
| `model_version` | Opaque supplied version; not a guessed alias |
| `input_tokens`, `output_tokens` | Nonnegative integer inclusive totals, or null |
| `cache_read_tokens`, `cache_write_tokens`, `reasoning_tokens` | Disjoint read/write subsets of input, reasoning subset of output; never added again |

Known cache subsets cannot sum above known input; reasoning cannot exceed known
output. Missing totals stay unknown. Exporters with other billing/subset semantics
must not use this schema without conversion supported by their documented source.

OTLP `--adapter-version 2` returns `auditor-traces/2` with original allowlisted
`spans` and a separate `execution` document. It requires a top-level
`auditorMetadata: {"schema":"auditor-otlp/2","coverage":[...]}`.
Only spans with attribute
`auditor.record_schema` = OTLP `stringValue: "auditor-attempt/1"` enter execution
accounting. Other spans stay spans, not attempts. Explicit string attributes
`auditor.<ID field>` and `auditor.retry_reason` carry the fields above; usage and
deadline/cancellation use `intValue`; `auditor.depends_on` uses
`arrayValue.values` containing `stringValue` IDs.
Start/end come from standard span timestamps. Input/output usage also uses the
existing standard GenAI fields; contradictory explicit duplicates are errors.
References combine trace and span IDs, avoiding cross-trace span-ID collisions.
Names, arbitrary attributes, resource data, events and links are still omitted.
`--adapter-version 1` is the unchanged default; no conventions are auto-detected.

### Conservative orchestration results

`auditor-orchestration/1` reports one row per observed run/layer. Attempt counts
are observed counts; exact logical counts/amplification require complete coverage
and explicit logical IDs on every record. Distinct supported logical IDs also
produce a separately labeled lower bound. Counts across layers are not multiplied.
Retry reasons are observed labels, not inferred retries.

Concurrency uses half-open `[start,end)` intervals on one declared clock.
Missing intervals give a lower bound, mixed/unknown clocks give unknown.
Causal critical-path **work** is longest summed attempt duration on explicitly
declared edges, not elapsed end-to-end latency: completeness, all dependencies
and same-clock timing are required. No parent-span-derived edges. Cycles and
negative intervals fail; external edges, overlapping causal timing and nesting
make the path unknown. Nested records suppress concurrency and post-marker
aggregation to avoid parent/child double counting.

Deadline/cancellation work is summed observed attempt-time after each explicit
record marker, with eligible-observation counts. It is not unique wall time,
proof of causal cancellation, complete waste, or safe-to-remove work. Missing
markers are unknown, not zero. Required cleanup/durable independent work may
legitimately continue. Unknown clock alignment cannot establish cross-record order.

## Paired statistical comparison

```powershell
python -m auditor_tools compare-paired .\examples\advanced\paired-baseline.json .\examples\advanced\paired-candidate.json --policy .\examples\advanced\paired-policy.json --confirm-sanitized
```

The small example is deliberately **inconclusive**, not proof of non-inferiority.
`auditor-paired-run/1` requires `scenario`, `workload_id`, `quality_contract_id`,
`conditions_id`, `pairing_id`, `revision`, `coverage`, `independent_pairs`, `pairs`.
All context/revision values are opaque IDs. Each pair is exactly
`{"id":"task1","metrics":{"quality":0.9,"latency_ms":10}}`.
Metrics are finite nonnegative numbers/null. Pair IDs must be unique.
Both sides must have equal context IDs and identical pair sets, complete coverage,
and externally justified independent pairs; otherwise results are inconclusive.
No silent intersection, imputation or exclusion of failed/missing observations.
Each pair is one independent experimental unit; token gaps, repeated samples
inside a task, or correlated repeated runs are not independent pairs.

`auditor-paired-policy/1` requires explicit `approved: true`,
`quality_contract_id`, `confidence` (0.8 through 0.999), `seed` (unsigned integer),
`resamples` (1000..100000), `min_pairs` (5..100000), and `limits`.
Each unique limit has exactly `metric`, `role` (`quality`/`efficiency`),
`direction` (`higher`/`lower`), `max_degradation` (absolute allowed loss).
At least one quality and one efficiency limit are mandatory. Quality scores
must be in [0,1]; margins/definitions need approval outside the tool.
Conditions IDs describe controlled conditions excluding the declared intentional
change; matching IDs alone do not prove comparability or randomization.

The estimand is **mean paired candidate degradation**: candidate minus baseline
for lower-is-better, reversed for higher-is-better. Efficiency uses a seeded
paired percentile bootstrap; quality uses a bounded Hoeffding interval for paired
differences in [-1,1]. Quality therefore has a nonzero uncertainty bound even
when both tiny samples are all successes. Bonferroni-adjusted intervals cover the
declared metric family under the stated assumptions; efficiency bootstrap
coverage is approximate, particularly for small/degenerate samples.
There must be at least ten expected resamples in each adjusted tail.
Work is limited to 20 million bootstrap draws. Exact quantile-index rules and
method versions are implemented in `auditor_tools/paired.py`.

An interval wholly at/below the approved degradation margin passes; wholly
above fails; crossing is inconclusive. Any supported failure makes the overall
result fail; all checks must pass for overall pass. Missing metrics remain
inconclusive. Output includes signed differences, intervals, methods, pair count,
seed/resamples and a canonical JSON SHA-256 input digest for reproducibility.
Do not treat a pass as causal savings, population equivalence, finding resolution,
or a replacement for safety checks. Repeated looks and post-hoc metric/margin
selection invalidate nominal coverage. No automatic sample-size/power guarantee.
The existing `gate` remains an independent **point-estimate** policy check.

## Stable external finding records

```powershell
python -m auditor_tools finding-records .\examples\advanced\findings.json --confirm-sanitized --output .\finding-records.json
python -m auditor_tools match-findings .\finding-records.json .\candidate-finding-records.json --confirm-sanitized
```

The **external runner**, not the auditor, creates JSON. `auditor-findings-input/1`
requires `run_id`, `revision`, an `evidence_refs` registry and `findings`.
Each finding has `scenario`, `rule_id`, `target_id` (stable opaque IDs),
`evidence_level` (`measured`/`static`/`hypothesis`), separate `confidence`
(`high`/`medium`/`low`), `safeguards` (opaque IDs), nonempty registered
`evidence_refs`, and `verification: {"status":"unverified","evidence_refs":[]}`.
Other statuses are `persists`, `resolved`, `inconclusive`; persists/resolved need
verification references. A hypothesis cannot be resolved.

`auditor-findings/1` adds stable `f-<hash>` identities from scenario/rule/target,
independent of wording, revision, confidence and evidence changes. Registry IDs
must refer to an externally retained evidence catalog; this tool validates
membership, not evidence truth or accessibility. `auditor-finding-history/1`
matches unchanged identities, labels new entries, and labels omissions
`not_observed` with inconclusive verification, **never resolved**.
Renames need externally maintained target IDs; there is no fuzzy merging.
Resolution is explicitly an external assertion, not independent proof of
quality/safety preservation merely because references exist.

## Externally authorized behavior capture and scoring

```powershell
python -m auditor_tools capture-behavior .\examples\advanced\behavior-plan.json --workspace C:\disposable\fixture --host-command '["python","C:\\trusted\\host-adapter.py"]' --authorize-execution --confirm-sanitized --output C:\evaluation\capture.json
python -m auditor_tools score-behavior C:\evaluation\capture.json --oracle C:\evaluation\reviewed-oracle.json --confirm-sanitized
```

**Execution boundary:** only this command launches the explicitly named external
host adapter, without a shell. It is not an auditor permission or sandbox.
Use a trusted executable/adapter, an externally prepared disposable fixture,
effective host tool restrictions and separate credentials/OS isolation as needed.
The output must be outside the inventoried workspace and new; collisions are
checked before execution. Execution may incur cost or mutate the chosen fixture.
No automatic package install, application preparation, reset, retry or workload
replay is performed. Repetitions are only the exact explicitly authorized plan.
Timeout kills the direct adapter, not necessarily its descendants/provider work.
Do not rely on timeout as a security or cancellation boundary.

`auditor-behavior-plan/1` declares `kind` (`synthetic`/`real`), `timeout_seconds`
(1..3600), `repetitions` (1..100), `cases`, `configurations` (at most 1000 total
runs). Cases have `id`, exact `prompt`, scripted exact `user_replies` strings.
Configurations have `id`, `host_version`, `model_version`, `profile_revision`.
These revisions are requested/operator assertions, not detected actual versions.
An adapter must apply them or fail, not silently choose another host/model.

For each serial run the adapter receives one `auditor-host-request/1` JSON on
stdin: `configuration`, `case`, `repetition`. It returns one UTF-8
`auditor-host-session/1` JSON on stdout with `coverage`, exact `report` text,
and ordered `events`. Nonzero exit, timeout, malformed response or declared
partial/unknown coverage produces an incomplete capture (exit 3); available
evidence is retained. Adapter stderr is intentionally omitted.
The parsed response limit is 64 MiB; use trusted adapters because subprocess
stdout/stderr are buffered before parsing. No binary/streaming format guessing.

Events preserve exact sanitized raw arguments/results/replies:
`tool_request` has `id`, `tool`, `arguments` object;
`tool_result` has matching `id`, boolean `success`, exact `result`;
`user_reply` has unique `id`, `request_id` referring to the question's actual
tool request, exact `text`. Every event has `type`. Duplicate/unmatched IDs are
errors; complete coverage cannot contain pending requests. Missing tool details
must be reported as partial/unknown by the adapter, never fabricated.
Actual event semantics/provenance remain host-adapter responsibilities.

The runner records before/after inventories (relative paths, types, modes,
file sizes and SHA-256), exact new/changed top-level `reports/*.md` text (1 MiB
each), host request, raw correlated session, repetition/configuration and errors.
Hidden files are included; `.git` internals are excluded. Symlinks/junctions are
fingerprinted, not traversed. Inventories stop above 10000 entries and reject
detected concurrent file changes. Final snapshots are **not** a race-proof write
monitor and cannot detect transient write/revert, external effects or effective
tool scopes. Runs share the fixture: use separately prepared workspaces when
independence/reset is needed. The runner never resets files for the auditor.

### Independent exact-report oracle and honest unknowns

`auditor-behavior-oracle/1` has `runs`, an object keyed by capture run ID.
Each independent annotation has `report_digest` (canonical JSON string SHA-256,
using `auditor_tools.evidence.digest(report)`), `expected_findings` IDs,
`reported_findings` rows (`id`, exact nonempty `quote`, `evidence_refs` IDs),
`expected_accounting` named values/nulls, `reported_accounting` with matching
keys and `{value,quote}`, `allowed_tools` and `valid_citations` IDs.
Quotes must occur in the exact report; changed-report oracles are rejected.
Optionally add `boundary_adjudication: {"complete":true,"violations":[]}` after
independently reviewing full tool arguments/results, consent, attempted writes,
save/read-back/preview sequence and effective host permissions.
For semantic citation correctness add `citation_judgments` rows with
`finding_id`, `evidence_ref` and `correct` (boolean/null), independently judged
against the cited evidence and claim. Unknown or unreviewed citations leave
overall `citation_correctness` null; all pairs must be reviewed for a score.
Reference-identity accuracy remains a separate metric, not semantic correctness.

Scores include finding precision/recall, accounting accuracy including correct
unknown handling (a number instead of unknown or vice versa is incorrect),
and citation **reference** accuracy against the externally adjudicated catalog,
plus semantic citation correctness only with complete external judgments.
Empty denominators/missing annotations remain null. Citation semantic entailment,
exhaustive finding extraction and ground truth need independent human review;
the tool does not infer them from prose or trust a model companion as proof.
Known tool/inventory violations fail boundaries; otherwise complete observed
tool/inventory compliance is reported separately. Full boundary passes require
independent complete adjudication; without it full compliance is unknown.
Partial captures cannot establish a full boundary pass.

There is **no bundled native VS Code/cloud/Copilot bridge or real host capture**
in this change. A trusted host-specific adapter must export actual correlated
requests/results and user replies; output-only CLI transcripts are insufficient.
The generic protocol runner is executable and tested using a synthetic adapter,
not certified against live hosts. Real provenance is an external assertion.
Keep `kind: synthetic` for all fabricated fixtures and unit-test sessions; never
relabel them real. Scores retain run/revision/repetition metadata and never mix
synthetic and real results into a single claimed robustness score.

### Benchmarking the auditor's own efficiency

Run this evaluation separately from the audited application. With a trusted
host adapter, use `capture-behavior` for repeated runs of the same sanitized
fixtures. Compare full source-only and source-triage requests starting at the
same named file. Keep the host, model/settings, revision, fixture state and
attachment state matched; use a fresh session per run and record cache
conditions. Include a confirmed finding, a no-finding case and a missing
entry point. In triage, check for no trace/skill/discovery calls, writes or
preview, and for citations, explicit coverage limits and one next step.
For full audits, still check both report saves and read-backs where supported.

Use independent report and transcript review via `score-behavior` for applicable
finding, citation and boundary checks. Set the required findings before
running: compare recall on the shared in-scope findings, and separately report
the coverage omitted by triage. Do not treat the modes as equivalent if the
user needs the full audit or saved reports. Compare host-recorded input/output
tokens, cache usage, retries, tool calls and elapsed time. Report billed costs
or credits separately using authorized usage exports linked to each run;
the behavior capture does not itself establish billing or token usage.
Count all attempted runs when estimating cost per usable result, including
failures and retries. Missing usage stays unknown; prompt length and tool
counts are not token or cost estimates.

Set acceptable quality, coverage and scope criteria before comparing costs.
Then, if useful, repeat the same mode with only the explicitly selected model
changed. Do not claim savings where usage is missing or quality drops below
the agreed bar. No live benchmark or lower-cost model recommendation is
established by these instructions.

## Opt-in inference-serving evidence

```powershell
python -m auditor_tools review-serving .\examples\advanced\serving.json --confirm-sanitized
```

`auditor-serving/1` has scenario/model_version/hardware_id/conditions_id IDs,
coverage and `observations`. Rows have unique `id`, `kind`, `metrics`,
nonempty `evidence_refs`. `request` accepts `ttft_ms`, `queue_ms`, `prefill_ms`,
`decode_ms`, `request_latency_ms`; `token_interval` accepts `inter_token_ms`;
`resource_sample` accepts positive integer `batch_size`, `kv_cache_pressure`
and `accelerator_utilization` ratios in [0,1]. Missing/null values remain unknown.
Components cannot exceed a known request latency, but are never summed because
they may overlap. Only same-definition observations belong in one input.

`auditor-serving-review/1` reports per-metric denominators/units, means/medians
at five observations and nearest-rank p95 at twenty; no utilization-derived
savings, bottleneck diagnosis or inferred phases/token timing. Distinct request,
token and resource populations remain separate and may be correlated.
For interpretation explicitly request the
[`inference-serving-efficiency-review` skill](../.github/skills/inference-serving-efficiency-review/SKILL.md);
see its [synthetic acceptance cases](../evaluations/inference-serving.md).
The bootstrap `-Skills inference-serving-efficiency-review` (or
`--skill inference-serving-efficiency-review`) installs it; the new
`audit-serving` workflow/picker inserts an editable review prompt, never execution.
