# Enforcing report-only writes at the host

The agent's read-only application access and report-only writes are
instructions: its `edit` tool is not path-scoped by the agent manifest. For
stronger guarantees, enforce a write scope in the host. These are examples;
verify syntax against your host version, which may differ.

## What to enforce

- Allow `create` only for new files matching `reports/*-audit-*.md`
  (or your chosen report directory).
- Deny edits to existing files and to `.github/agents/`, `.github/skills/`,
  `.agents/`, `.claude/`, source, configuration and trace directories.
- Deny shell/command tools; the agent never needs them.

## VS Code / Copilot CLI

Use your host's tool-permission or path-allow-list setting (for example,
workspace-level permissions or an organization policy) to restrict the `edit`
tool to the report directory. Prefer a dedicated, version-controlled
`reports/` directory so new reports are reviewable in a diff.

## Verifying

After a run, check that only new files exist under `reports/` and that
`git status --short` shows no modified existing files:

```text
git status --short
git diff --name-only
```

A clean `git diff --name-only` with only new untracked report files indicates
the instructions were followed. This is an after-the-fact check, not a
sandbox; unsupported hosts remain instruction-only.
