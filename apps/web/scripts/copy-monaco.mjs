import { copyFileSync, globSync, mkdirSync, rmSync } from "node:fs";

// Only the worker is served directly. The prebuilt editor embeds its own DOMPurify.
const workers = globSync("node_modules/monaco-editor/min/vs/assets/editor.worker-*.js");
if (workers.length !== 1) throw new Error("Expected a single Monaco editor worker");
mkdirSync("public/monaco", { recursive: true });
rmSync("public/monaco/vs", { recursive: true, force: true });
copyFileSync(workers[0], "public/monaco/editor.worker.js");
