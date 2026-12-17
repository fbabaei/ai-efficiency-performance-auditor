const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");
const { startAudit } = require("../src/start-audit");
const catalog = require("../resources/catalog.json");

async function fixture(t, { goal, files = [], scenario, confirm = true, multipleRoots = false, linked = false } = {}) {
  const temp = await fs.mkdtemp(path.join(os.tmpdir(), "guided-audit-"));
  t.after(() => fs.rm(temp, { recursive: true, force: true }));
  const root = path.join(temp, "application");
  await fs.mkdir(root);
  for (const file of ["main flow.py", "before.md", "after.md", "change.patch"]) {
    await fs.writeFile(path.join(root, file), "file content must not enter the draft");
  }
  await fs.writeFile(path.join(temp, "outside.md"), "");
  if (linked) {
    const external = path.join(temp, "external");
    await fs.mkdir(external);
    await fs.writeFile(path.join(external, "report.md"), "");
    await fs.symlink(external, path.join(root, "linked"), "junction");
  }
  const uri = (name) => ({ scheme: "file", fsPath: path.join(root, name) });
  const workspaceFolders = [{ uri: uri("") }];
  if (multipleRoots) workspaceFolders.push({ uri: uri("..") });
  const events = [];
  const vscode = {
    workspace: { workspaceFolders },
    window: {
      async showQuickPick(items, { title }) {
        events.push(["menu", title, items.map(({ label }) => label)]);
        const command = goal ?? "audit-start";
        return items.find((item) => item.command === command) ?? items.find((item) => item.command === "more");
      },
      async showOpenDialog(options) {
        events.push(["file", options]);
        const file = files.shift();
        return file ? [uri(file)] : undefined;
      },
      async showInputBox() {
        events.push(["scenario"]);
        return scenario;
      },
      async showWarningMessage(message, options) {
        events.push(["confirm", message, options]);
        return confirm ? "Insert draft" : undefined;
      },
      async showErrorMessage(message) { events.push(["error", message]); },
    },
    commands: {
      async getCommands() { return ["workbench.action.chat.open"]; },
      async executeCommand(...args) { events.push(["execute", ...args]); },
    },
  };
  await startAudit(vscode, async () => catalog);
  return events;
}

test("the full source-only option confirms scope before unsent insertion", async (t) => {
  const events = await fixture(t, { files: ["main flow.py"] });
  assert.deepEqual(events.map(([event]) => event), ["menu", "file", "confirm", "execute"]);
  assert.deepEqual(events[0][2], ["Quick source triage", "Live Companion", "Full source-only audit", "More options"]);
  assert.match(events[2][1], /replaces any existing Chat draft.*`main flow\.py`.*code and configuration only/);
  assert.equal(events[2][2].modal, true);
  const [, command, { query, isPartialQuery }] = events[3];
  assert.equal(command, "workbench.action.chat.open");
  assert.equal(isPartialQuery, true);
  assert.match(query, /Start at `main flow\.py`\./);
  assert.match(query, /Do not read traces, run commands\/workloads/);
  assert.doesNotMatch(query, /<|Scout|file content/);
});

test("quick triage inserts a short Chat-only request, with no report writes", async (t) => {
  const events = await fixture(t, { goal: "triage", files: ["main flow.py"] });
  assert.match(events.find(([event]) => event === "confirm")[1], /No traces, commands, workloads, files written or preview/);
  assert.deepEqual(events.at(-1), ["execute", "workbench.action.chat.open", {
    query: "Use source triage for one AI request flow starting at `main flow.py`. Return the verdict in Chat only.",
    isPartialQuery: true,
  }]);
});

test("Live Companion drafts one run without reading or attaching evidence", async (t) => {
  const events = await fixture(t, { goal: "live", scenario: " run-1 " });
  assert.deepEqual(events.map(([event]) => event), ["menu", "scenario", "confirm", "execute"]);
  assert.match(events[2][1], /Select AI Efficiency Live Companion.*sanitized feedback/);
  const { query, isPartialQuery } = events[3][2];
  assert.equal(isPartialQuery, true);
  assert.match(query, /completed run `run-1`.*only the sanitized feedback/);
  assert.match(query, /Do not inspect source, open artifacts, run commands, or create reports/);
});

test("specialist drafts bind the selected evidence and keep their original safeguards", async (t) => {
  const cases = [
    [{ goal: "audit-compare", files: ["before.md", "after.md"], scenario: "Answer a question" },
      /Baseline: `before\.md`\nCandidate: `after\.md`\nScenario: Answer a question/, /audit-comparison/],
    [{ goal: "audit-change", files: ["change.patch"] }, /`change\.patch`/, /change-impact-review/],
    [{ goal: "audit-summary", files: ["before.md"] }, /`before\.md`/, /one new Executive Summary/],
  ];
  for (const [options, expected, scope] of cases) {
    const events = await fixture(t, options);
    assert.deepEqual(events[1][2], ["Compare two audits", "Review a change", "Summarize a report"]);
    assert.match(events.find(([event]) => event === "confirm")[1], scope);
    const { query, isPartialQuery } = events.at(-1)[2];
    assert.equal(isPartialQuery, true);
    assert.match(query, expected);
    assert.match(query, /[Tt]races/);
    assert.doesNotMatch(query, /<[^>]+>|file content/);
  }
});

test("invalid selections and cancellation leave the Chat draft untouched", async (t) => {
  const cases = [
    [{ files: ["../outside.md"] }, /inside the application folder/],
    [{ goal: "audit-summary", files: ["linked/report.md"], linked: true }, /inside the application folder/],
    [{ goal: "audit-change", files: ["before.md"] }, /\.diff or \.patch/],
    [{ goal: "audit-compare", files: ["before.md", "before.md"] }, /two different/],
    [{ multipleRoots: true }, /one local application folder/],
    [{ files: [] }, null],
    [{ goal: "audit-compare", files: ["before.md", "after.md"] }, null],
    [{ goal: "live", scenario: "run-1\nextra text" }, /Enter a run ID/],
    [{ goal: "live" }, null],
    [{ goal: "live", scenario: "run-1", confirm: false }, null],
    [{ files: ["main flow.py"], confirm: false }, null],
  ];
  for (const [options, expected] of cases) {
    const events = await fixture(t, options);
    assert.ok(!events.some(([event]) => event === "execute"));
    const error = events.find(([event]) => event === "error");
    if (expected) assert.match(error?.[1] ?? "", expected);
    else assert.equal(error, undefined);
  }
});
