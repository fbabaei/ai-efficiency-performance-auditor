const fs = require("node:fs/promises");
const path = require("node:path");
const { confirmAndInsertDraft, reportDraftError } = require("./insert-prompt");

const source = { label: "Full source-only audit", description: "Broader review with shareable reports", command: "audit-start" };
const more = { label: "More options", description: "Compare reports, review a diff, or summarize", command: "more" };
const compare = { label: "Compare two audits", command: "audit-compare" };
const change = { label: "Review a change", command: "audit-change" };
const summary = { label: "Summarize a report", command: "audit-summary" };
const triage = { label: "Quick source triage", description: "One code path, no trace or report", command: "triage" };
const live = { label: "Live Companion", description: "Feedback on one completed run with sanitized evidence", command: "live" };
const markdown = { Markdown: ["md", "markdown"] };
const patches = { "Diff or patch": ["diff", "patch"] };

async function selectFile(vscode, folder, root, title, filters) {
  const selection = await vscode.window.showOpenDialog({
    title,
    openLabel: "Use file",
    defaultUri: folder,
    canSelectFiles: true,
    canSelectFolders: false,
    canSelectMany: false,
    filters,
  });
  if (!selection?.length) return;
  const [uri] = selection;
  if (uri.scheme !== "file") throw new Error("Select a local file in the application folder");
  const canonical = await fs.realpath(uri.fsPath);
  const relative = path.relative(root, canonical);
  const segments = relative.split(path.sep);
  const allowedExtensions = filters && Object.values(filters).flat();
  if (!relative || path.isAbsolute(relative) || segments[0] === ".." ||
      segments.some((segment) => segment.toLowerCase() === ".git") ||
      /[<>`\\\x00-\x1f\x7f]/u.test(segments.join("/")) ||
      !(await fs.stat(canonical)).isFile()) {
    throw new Error("Select a regular file inside the application folder with a supported path");
  }
  if (allowedExtensions && !allowedExtensions.includes(path.extname(relative).slice(1).toLowerCase())) {
    throw new Error(`Select a file ending in ${allowedExtensions.map((ext) => `.${ext}`).join(" or ")}`);
  }
  return segments.join("/");
}

function fill(template, replacements) {
  let prompt = template;
  for (const [placeholder, value] of replacements) {
    if (prompt.split(placeholder).length !== 2) {
      throw new Error(`Guided template input ${placeholder} is missing or ambiguous`);
    }
    prompt = prompt.replace(placeholder, () => value);
  }
  if (/<[^>\n]+>/u.test(prompt)) throw new Error("Guided template has an unfilled input");
  return prompt;
}

async function startAudit(vscode, loadCatalog) {
  try {
    const folders = vscode.workspace.workspaceFolders ?? [];
    if (folders.length !== 1 || folders[0].uri.scheme !== "file") {
      throw new Error("Open one local application folder to use Start Audit");
    }
    const folder = folders[0].uri;
    const root = await fs.realpath(folder.fsPath);
    let goal = await vscode.window.showQuickPick([triage, live, source, more], {
      title: "Auditor: Start Audit",
      placeHolder: "Choose based on your evidence and the result you need",
    });
    if (goal?.command === more.command) {
      goal = await vscode.window.showQuickPick([compare, change, summary], { title: "Auditor: More options" });
    }
    if (!goal) return;
    const pick = (title, filters) => selectFile(vscode, folder, root, title, filters);
    const ref = (file) => "`" + file + "`";
    if (goal.command === live.command) {
      const validateInput = (text) => /^[A-Za-z0-9][A-Za-z0-9._:-]*$/u.test(text.trim())
        ? undefined : "Enter a run ID using letters, digits, dots, underscores, colons, or hyphens.";
      const run = await vscode.window.showInputBox({
        title: "Which completed run should the Live Companion review?",
        prompt: "Enter the run ID from your sanitized export, not the evidence itself.",
        validateInput,
      });
      if (run === undefined) return;
      const error = validateInput(run);
      if (error) throw new Error(error);
      await confirmAndInsertDraft(vscode,
        `Review completed run ${ref(run.trim())} using only the sanitized feedback I paste below. ` +
        "Return up to three cited observations and one next step for each in Chat. " +
        "Do not inspect source, open artifacts, run commands, or create reports.\n\n",
        "Select AI Efficiency Live Companion and paste only the sanitized feedback for this run before sending. " +
        "The picker does not read or attach evidence.",
      );
      return;
    }
    if (goal.command === triage.command) {
      const file = await pick("Choose the file where one AI request starts");
      if (!file) return;
      await confirmAndInsertDraft(vscode,
        `Use source triage for one AI request flow starting at ${ref(file)}. Return the verdict in Chat only.`,
        `Start at ${ref(file)}. Read only the required guidance, entry point and direct dependencies. ` +
        "No traces, commands, workloads, files written or preview. " +
        "Select AI Efficiency & Performance Auditor and review attachments before sending.",
      );
      return;
    }

    const entry = (await loadCatalog()).find(({ command }) => command === goal.command);
    if (!entry) throw new Error(`Prompt template not found: ${goal.command}`);
    let replacements;
    let scope;
    if (goal.command === source.command) {
      const file = await pick("Choose the file where one AI request starts");
      if (!file) return;
      replacements = [
        ["Audit this scenario: <one task the application performs>.", "Audit one AI request flow."],
        ["<actual entry-point path and function if known>", ref(file)],
      ];
      scope = `Start at ${ref(file)}. Read code and configuration only; create a new report pair.`;
    } else if (goal.command === compare.command) {
      const baseline = await pick("Choose the baseline audit report", markdown);
      if (!baseline) return;
      const candidate = await pick("Choose the candidate audit report", markdown);
      if (!candidate) return;
      const normalize = (file) => process.platform === "win32" ? file.toLowerCase() : file;
      if (normalize(baseline) === normalize(candidate)) throw new Error("Choose two different audit reports");
      const validateInput = (text) => !text.trim() || /[<>\x00-\x1f\x7f]/u.test(text)
        ? "Enter a short, single-line scenario without angle brackets."
        : undefined;
      const scenario = await vscode.window.showInputBox({
        title: "What task do both reports cover?",
        prompt: "For example: Answer a customer support question",
        validateInput,
      });
      if (scenario === undefined) return;
      const error = validateInput(scenario);
      if (error) throw new Error(error);
      replacements = [
        ["<exact existing before-report path>", ref(baseline)],
        ["<exact existing after-report path>", ref(candidate)],
        ["<the task being compared>", scenario.trim()],
      ];
      scope = `Compare ${ref(baseline)} (baseline) and ${ref(candidate)} (candidate) only; create a new report pair.`;
    } else if (goal.command === change.command) {
      const file = await pick("Choose an existing diff or patch file", patches);
      if (!file) return;
      replacements = [["reviews\\<change>.diff", ref(file)]];
      scope = `Review ${ref(file)} only without applying it; create a new report pair.`;
    } else {
      const file = await pick("Choose the audit report to summarize", markdown);
      if (!file) return;
      replacements = [["<exact existing audit report path, or report pasted below>", ref(file)]];
      scope = `Read ${ref(file)} only; create one new Executive Summary.`;
    }

    const skills = entry.skills.length ? ` Install the required skill first: ${entry.skills.join(", ")}.` : "";
    await confirmAndInsertDraft(vscode, fill(entry.prompt, replacements),
      `${scope} No trace reads, commands, workload execution or overwrites. ` +
      "Select AI Efficiency & Performance Auditor and review attachments before sending." + skills,
    );
  } catch (error) {
    await reportDraftError(vscode, error);
  }
}

module.exports = { startAudit };
