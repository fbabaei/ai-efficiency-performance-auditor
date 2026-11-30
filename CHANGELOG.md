# Changelog

## 0.5.0 - Unreleased

### 2026-11-30

**Merged in [PR #3](https://github.com/fbabaei/ai-efficiency-performance-auditor/pull/3): auditor capability expansion**

- Add separately authorized, repeatable host-adapter captures with correlated
  tool events, exact sanitized report text and before/after workspace inventories.
  Bind scoring to the exact report and an independent oracle for findings,
  accounting, citations and boundaries. Partial, unknown or failed captures
  retain available evidence and exit 3.
- Add `auditor-execution/1` and opt-in OTLP v2 with explicit run, layer, attempt,
  timing and coverage metadata. Keep OTLP v1 as the default. Analyze retry
  amplification, observed concurrency, work on explicit causal paths and
  attempt time after deadline or cancellation when evidence supports it. Use
  iterative causal analysis to handle deep dependency chains.
- Add reproducible paired statistical comparisons with approved quality margins
  and pass/fail/inconclusive outcomes, separate from the existing deterministic
  gate. Add stable external finding IDs and history; an omitted finding is not
  a verified resolution.
- Add opt-in inference-serving review and an offline summary of supplied TTFT,
  inter-token gaps, queueing, prefill/decode, batching, KV-cache pressure and
  accelerator utilization. Add the sixteenth workflow to bootstrap and the
  prompt picker without renumbering existing workflows or granting the auditor
  execution permissions.
- Add CLI documentation, synthetic examples and tests. The adapter was
  exercised synthetically, not certified on VS Code, Copilot CLI or a cloud
  host. Semantic grading and full boundary adjudication still require
  independent review.

**Merged in [PR #4](https://github.com/fbabaei/ai-efficiency-performance-auditor/pull/4): optional-review routing and write-scope guidance**

- Compact the skill list and add a routing precedence rule and a packaging
  check for skill declarations. Add and link the initial
  [host write-scope guide](docs/host-write-scopes.md). The guide describes a
  policy; it does not install or enforce one.

**Follow-up: routing and write verification**

- Restore discovery exclusions for comparison-only, named diff/snapshot, gate,
  and report-only planning/readiness. When an app audit is requested alongside
  one of those reviews, discover only within the app audit's scope.
- Check skill declarations specifically in the routing section. Add four
  [file-access acceptance cases](evaluations/advisory-skills.md#routing-and-file-access-regression-cases)
  covering app-plus-readiness, report-only planning/readiness, comparison-only,
  and named-diff requests. The cases have not been run on a live host.
- Clarify that Git status is a partial after-run check, and that hashed
  inventories cover more final in-workspace changes but cannot prove host
  enforcement. Recommend read-only mode with manual saves when create-only
  restrictions can't be enforced.

### Earlier 0.5.0 changes

- Enable standalone PowerShell and Bash bootstrap scripts to clone or reuse
  the auditor checkout before opening the interactive setup menu.
- Add a goal-based interactive bootstrap menu for all 15 audit workflows.
  Install the chosen skills and draft a scoped Scout prompt from the shared
  catalog, with optional email and Teams delivery instructions.
- Add a separate, optional VS Code prompt-picker extension covering all 15
  catalog workflows. Slash-style names in its picker insert editable, unsent
  Chat drafts with replacement consent and explicit errors. Generate bundled
  text from the existing catalog without modifying the auditor or permissions.
  Document that native slash interception is unsupported and prefill uses a
  version-sensitive command; automated mocked checks are not live-host proof.
- Add `/audit-observability` to the picker and a matching copy/paste template.
  Keep report-only reviews confined to the named report, allow explicitly named
  runtime exports in scoped source reviews after sanitization checks, and
  distinguish configured signals from observed capture and alert readiness.
- Complete the beginner prompt catalog with a goal-based index, consistent
  prerequisites/inputs/outputs/next steps, a base-only starting prompt and
  standalone retrieval, orchestration, service, before/after, trace-only and
  existing-report summary templates. Preserve opt-in modes, sanitization,
  source/report-only boundaries and offline-tool execution separation.
- Complete the remaining modular advisory extensions: opt-in measurement-readiness
  and efficiency-budget-review skills, plus finding-level verification rules
  within audit-comparison. Add separately invoked Python standard-library
  offline OTLP JSON metadata import and approved budget/regression gates, with
  sanitized-input confirmation, explicit unknowns, task-success guardrails,
  failed-request cost accounting, exclusive output creation and CI exit codes.
  Document versioned contracts, synthetic examples and acceptance coverage;
  no telemetry collection, benchmark execution or new live agent claim.
- Add opt-in change-impact-review for supplied diffs and named source snapshots,
  bounded affected-path review, side-aware citations and evidence-backed
  regression attribution. Preserve read-only inputs, no Git/network execution,
  shared budgets and one report pair. Document usage, acceptance cases and
  architecture status; declaration checks do not establish live model behavior.
- Add opt-in recommendation-planning as a separate skill for evidence-linked
  developer handoff cards, dependencies/blockers, effort rationale, safeguards,
  proposed acceptance checks and rollback criteria. Preserve report-only writes,
  supplied-report provenance and shared budgets; document module boundaries and
  the unimplemented extension roadmap. Add declaration checks and manual
  acceptance cases without claiming live validation or introducing a runner.
- Rename the agent to AI Efficiency & Performance Auditor, its definition/CLI ID
  to `ai-efficiency-performance-auditor`, and the repository to
  `fbabaei/ai-efficiency-performance-auditor`. Update prompts, optional skill
  references and installation/upgrade documentation without expanding permissions.
- Document reusable focused first-audit and deep-analysis prompts, their skill
  prerequisites and source-only/report-only boundaries.
- Bump the active agent methodology, reusable prompts and evaluation version to
  0.5.0. Preserve historical capture versions and internal advisory contract IDs;
  this candidate bump does not publish a release or establish live-host validation.
- Add opt-in audit-comparison, context-retrieval-review and orchestration-efficiency
  skills without new tools/permissions. Cover comparable per-request deltas,
  quality/confounder limits, versioned context/consumption, layer-specific retry
  and cache/fan-out metrics, cancellation and safe Mermaid report text. Add
  internal advisory evidence/report contracts, synthetic positive/negative
  acceptance cases and selected companion checks; no new live validation claimed.
- Add a separate executable captured-output conformance checker and synthetic
  mutation cases for stop states, coverage, reconciliation, percentile thresholds
  and scoped impact. Reuse summary validation without changing historical
  accounting/reporting schemas. Require explicit coverage rows, align service
  ranking with core scope rules, and document the prioritized v0.5.0 acceptance
  backlog and remaining live/semantic gaps; no new agent captures are claimed.
- Keep one shared VS Code/CLI/experimental-cloud profile below the cloud prompt
  limit and explicitly require user selection. Consolidate evidence invariants;
  add deterministic correlation/normalization, reconciliation, scenario-local
  versus measured workload impact, provenance and safety inventories, and
  statistical validation criteria.
- Allow one batched exact-path sanitization preflight without payload access.
  Validate drafts before create-once report writes, cap filename probes, and
  disclose partial/invalid artifacts without repair or retries. Use portable
  visible citations and manual preview fallback when interaction is unavailable.
  Extend existing offline contracts and host/model conformance cases; preserve
  discovery caps and make no new live-behavior claims.

## 0.4.0 - Previous candidate

- Add an opt-in, framework-neutral service-performance review skill with separate
  service impact reporting, lifecycle/backpressure safeguards, and manual
  behavior cases. Preserve audit permissions and existing orchestration checks;
  no new live-model or measured application-performance evidence is claimed.
- Read supplied source entry points before source enumeration and narrow
  discovery to the remaining budget; oversized results still exhaust it.
- Save the complete six-section audit under `reports/` alongside the Executive
  Summary, with independent no-overwrite paths, read-back verification, and
  cross-links. Update both reusable prompts and retain summary-only preview consent.
- Reject hidden-only Markdown source citations and invented locations anywhere
  in missing-source summaries; safely compare oversized line numbers. Verify
  91 offline tests and rescore unchanged captures without replacing prior scores.
- Keep source paths/ranges visible in report citations and summary location cells;
  cite repeated calls separately from unrelated return statements.
- Close reporting-checker false passes for substring symbols/trace IDs,
  malformed citation suffixes and extra empty table columns, with regression
  coverage that retains Markdown punctuation and Windows-path support.
- Allow separate context citations alongside exact read-site evidence without
  accepting broader ranges as substitutes; record focused live reporting results
  and remaining host-interaction limitations.
- Add four focused reporting evaluation cases and a captured-Markdown checker for
  multi-site source ranges, trace-only unknown locations, supplied-report
  provenance, priority tables and both summary length limits. Add negative
  checker tests and manual host checks without expanding restricted audit tools
  or claiming new live model evidence.
- Require actionable symbols/ranges, all relevant redundancy sites and explicit
  unknown/supplied provenance in detailed findings and Executive Summaries.
- Add an evidence-backed Markdown Executive Summary of weak areas and recommended
  improvements alongside detailed audits, with report-only creation, no
  overwrites, and explicit consent before optional local preview. Document
  host-specific tools, unsaved/unsupported fallbacks, and separate host checks.
- Narrow discovery to exact guidance/manifest and named trace paths, with scoped
  source/skill globs instead of broad profile or sibling-trace enumeration.
- Accept scoped root-relative glob equivalents, application-manifest reads and
  validated top-level fixture listings in the session checker. Correlate rejected
  starts with their real completions without granting evidence eligibility.
- Document that CLI ignores `agents` and `argument-hint`; enforce the effective
  read/search-only tool surface separately and isolate evaluation host settings.
- Record 66 passing offline tests and fresh application/trace-only live captures:
  both original reports and session checks pass after checker-only finite-pattern
  compatibility fixes; preserve earlier failed-session evidence and host caveats.
- Require an independently established payload-free boundary before the first
  runtime metadata read; unknown boundaries require exact-path user sanitization
  confirmation instead of a speculative three-line read.
- Bind metadata results to unchanged reference fixtures and complete top-level
  metadata members; reject record-level sanitization markers.
- Add explicit trace-only session scope, reject ambiguous failed glob results,
  and require the currency field even when its value is unknown.
- Require exact-file content search paths; reject directory searches even with
  basename globs that can match unrelated nested files.
- Add an audit-wide exploration cap alongside per-scenario and shared-guidance
  limits; define line counting and the exact-path, user-confirmed sanitization
  exception for artifacts whose metadata cannot be isolated safely.
- Harden session checks against glob and files-only search scope bypasses and
  require sequential metadata reads in ranges of no more than three lines.
- Require exact integer types for integer report metrics.
- Add a priced retry fixture with complete failed-attempt usage and independently
  verified USD cost accounting; require the matching currency in the report.
- Expand the synthetic suite to 20 scenarios (eight tool and twelve model cases).
- Record that the 0.3.0 host smoke evaluation does not validate this candidate.
- Bind session paths to an explicit actual workspace root; handle absolute and
  relative guidance consistently and reject outside-root paths and symlink escapes.
- Require correlated tool results, completed metadata eligibility checks for every
  trace, and result-based audit-wide/shared-guidance/per-file hard-budget checks.
- Reject duplicate or contradictory limitation categories in both companion formats.
- Align sanitization documentation around metadata labels and direct exact-path
  user confirmation; document the checker capture contract and remaining manual
  per-scenario and exception review.
- Record 0.4.0 CLI application and trace-only smoke results, the initial
  currency-field schema failure, and compatibility corrections for native failed
  reads, empty globs and skill discovery without claiming multi-run reliability.

This is a candidate version, not a published Git tag or GitHub release.

## 0.3.0 - Previous candidate

- Extend the existing read-only agent to audit unnecessary model calls alongside
  tool calls without changing its permissions.
- Rename the profile to AI Efficiency Auditor and its definition to
  `ai-efficiency-auditor.agent.md`; update CLI examples and document replacement
  of the old installed definition. The GitHub repository name is unchanged.
- Map inference purpose and dependencies; separate logical model calls, attempts,
  token accounting, prompt caching, latency, and supported pricing.
- Detect demonstrated redundant inference and unused results; keep unverified
  prompt trimming, step consolidation, and model downsizing as hypotheses.
- Group findings by impact dimension and prevent overlapping tool/model savings
  or cached/reasoning token subsets from being counted twice.
- Add nine initial model scenarios alongside the original eight tool scenarios, with
  offline accounting, false-positive, and report-checker regressions.
- Preserve the historical 0.2.0 smoke evidence and record restricted 0.3.0
  application and trace-only CLI smoke evaluations, with their limitations.
- Add explicitly scoped trace-only audits without requiring a source manifest;
  preserve sanitization gates and disclose missing implementation evidence.
- Harden session search-scope checking and require structured limitation categories
  and source citations in the synthetic companion report.
- Add two source-anchored model cases that require reasoning about discarded
  output and ambiguous repeated inference without stating the conclusion in traces.
- Accept Windows and POSIX separators in structured evidence paths after the
  trace-only host evaluation exposed an overly strict checker.

This is a candidate version, not a published Git tag or GitHub release.

## 0.2.0 - Previous candidate

- Move usage documentation out of agent-discovery directories.
- Clarify runtime-artifact sanitization, scope selection, exploration budgets,
  framework guidance, confidence ranking, and citation portability.
- Record methodology version and available audit provenance in reports.
- Add eight synthetic evaluation fixtures, offline checks, and CLI session
  verification; record one passing smoke evaluation and its limitations.
- Require header-only runtime eligibility reads after a behavioral regression
  exposed an unmarked payload read.
- Document organization distribution and CLI invocation separately from hosted
  execution; cloud audit-only behavior remains experimental.
- Add the MIT license.

This is a candidate version, not a published Git tag or GitHub release.

## Initial publication

- Publish the read-only agent and introductory documentation.
