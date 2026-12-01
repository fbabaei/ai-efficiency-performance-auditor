const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");
const { insertPrompt } = require("../src/insert-prompt");
const { startAudit } = require("../src/start-audit");

test("the contributed command loads its packaged catalog and registers disposal", async () => {
  const manifest = require("../package.json");
  const subscriptions = [];
  const catalog = fs.readFileSync(path.resolve(__dirname, "..", "resources", "catalog.json"));
  const handlers = new Map();
  let requestedUri;
  let offeredItems;
  const disposable = { dispose() {} };
  const vscode = {
    Uri: { joinPath: (...segments) => segments.join("/") },
    commands: {
      registerCommand(command, callback) {
        handlers.set(command, callback);
        return disposable;
      },
    },
    workspace: {
      fs: {
        async readFile(uri) {
          requestedUri = uri;
          return catalog;
        },
      },
    },
    window: {
      async showQuickPick(items) {
        offeredItems = items;
        return undefined;
      },
      async showErrorMessage(message) {
        assert.fail(message);
      },
    },
  };
  const moduleObject = { exports: {} };
  vm.runInNewContext(
    fs.readFileSync(path.resolve(__dirname, "..", manifest.main), "utf8"),
    {
      module: moduleObject,
      Buffer,
      require(name) {
        if (name === "vscode") return vscode;
        if (name === "./insert-prompt") return { insertPrompt };
        if (name === "./start-audit") return { startAudit };
        assert.fail(`Unexpected dependency: ${name}`);
      },
    },
  );
  moduleObject.exports.activate({ subscriptions, extensionUri: "extension" });
  assert.deepEqual(subscriptions, [disposable, disposable]);
  assert.deepEqual([...handlers.keys()].sort(), manifest.contributes.commands.map(({ command }) => command).sort());
  await handlers.get("auditor.insertPrompt")();
  assert.equal(requestedUri, "extension/resources/catalog.json");
  assert.equal(offeredItems.length, 16);
});
