const vscode = require("vscode");
const { insertPrompt } = require("./insert-prompt");
const { startAudit } = require("./start-audit");

function activate(context) {
  async function loadCatalog() {
    const uri = vscode.Uri.joinPath(context.extensionUri, "resources", "catalog.json");
    const bytes = await vscode.workspace.fs.readFile(uri);
    return JSON.parse(Buffer.from(bytes).toString("utf8"));
  }
  context.subscriptions.push(
    vscode.commands.registerCommand("auditor.insertPrompt", () => insertPrompt(vscode, loadCatalog)),
    vscode.commands.registerCommand("auditor.startAudit", () => startAudit(vscode, loadCatalog)),
  );
}

module.exports = { activate };
