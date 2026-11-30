# Enforcing report-only writes at the host

The agent's read-only application access and report-only writes are
instructions: its `edit` tool is not path-scoped by the agent manifest. For
stronger guarantees, use a host that can enforce the policy below. The repo
does not supply a verified VS Code or Copilot CLI configuration for this policy.

## What to enforce

- Allow `create` only for new files matching `reports/*-audit-*.md`
  (or your chosen report directory).
- Deny edits to existing files and to `.github/agents/`, `.github/skills/`,
  `.agents/`, `.claude/`, source, configuration and trace directories.
- Deny shell/command tools; the agent never needs them.

## Verify host enforcement separately

Check the effective permissions for your host version. In a disposable
workspace, verify that the host allows a new report but blocks overwriting an
existing report and writing outside the approved directory. A path allowlist
alone does not enforce create-only access. If the host cannot enforce the full
policy, use a read/search-only configuration and save reports manually when
you need an enforced read-only run.

## Spot-check final workspace changes

Start with a clean checkout and compare Git status before and after the run:

```text
git status --short --untracked-files=all
```

New untracked reports and no other entries are consistent with the policy, but
Git status misses ignored files and writes outside the checkout. For stronger
evidence, the [authorized behavior capture runner](advanced-offline-tooling.md#externally-authorized-behavior-capture-and-scoring)
compares before/after inventories with file hashes, including ignored and hidden
files but excluding `.git` internals. Neither check detects transient writes or
writes outside the inventoried workspace, or proves that the host enforced the
policy.
