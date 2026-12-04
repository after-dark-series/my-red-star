import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { spawn } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const directory = path.dirname(fileURLToPath(import.meta.url));
const codeRoot = path.resolve(process.env.MARKER_CODE_ROOT || path.join(directory, ".."));
const repoRoot = path.resolve(process.env.REPO_ROOT || codeRoot);
const publicRoot = path.join(directory, "public");
const port = Number(process.env.PORT || 4180);
const host = process.env.HOST || "127.0.0.1";
const python = process.env.MARKER_PYTHON || path.join(codeRoot, ".venv/bin/python");
const mime = { ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8" };

function send(res, status, body, type = "application/json; charset=utf-8") {
  res.writeHead(status, { "content-type": type, "cache-control": "no-store" });
  res.end(type.startsWith("application/json") ? JSON.stringify(body) : body);
}

function parseEnv(raw) {
  const result = {};
  for (const line of raw.split(/\r?\n/)) {
    const match = /^\s*(?:export\s+)?([A-Z_]+)\s*=\s*(.*?)\s*$/.exec(line);
    if (!match) continue;
    let value = match[2];
    if (/^(["']).*\1$/.test(value)) value = value.slice(1, -1);
    else value = value.replace(/\s+#.*$/, "");
    result[match[1]] = value;
  }
  return result;
}

async function configuration() {
  let saved = {};
  for (const relative of [".env", "artifacts/.env"]) {
    try { saved = parseEnv(await readFile(path.join(repoRoot, relative), "utf8")); break; }
    catch (error) { if (error.code !== "ENOENT") throw error; }
  }
  const env = { ...saved, ...process.env };
  if (!env.MARKER_PAGE || !env.MARKER_WINDOW) {
    throw new Error("Set MARKER_PAGE and MARKER_WINDOW in .env or the shell.");
  }
  return { page: env.MARKER_PAGE, window: env.MARKER_WINDOW,
    source: env.RENDER_SOURCE || "02_pages" };
}

async function readJson(req) {
  const chunks = [];
  let length = 0;
  for await (const chunk of req) {
    length += chunk.length;
    if (length > 40 * 1024 * 1024) throw new Error("Request exceeds 40 MB.");
    chunks.push(chunk);
  }
  return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}");
}

function bridge(operation, config, payload = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(python, ["-m", "marker.backend.marker"], { cwd: codeRoot,
      env: {...process.env, PYTHONPYCACHEPREFIX:path.join(codeRoot,"cache/python")},
      stdio: ["pipe", "pipe", "pipe"] });
    const stdout = [], stderr = [];
    const timer = setTimeout(() => { child.kill(); reject(new Error("Marker render timed out.")); }, 120000);
    child.stdout.on("data", chunk => stdout.push(chunk));
    child.stderr.on("data", chunk => stderr.push(chunk));
    child.on("error", error => { clearTimeout(timer); reject(new Error(`Cannot start Python renderer: ${error.message}`)); });
    child.stdin.on("error", () => {});
    child.on("close", code => {
      clearTimeout(timer);
      try {
        const result = JSON.parse(Buffer.concat(stdout).toString("utf8"));
        if (code !== 0 || result.error) {
          const error = new Error(result.error || "Renderer failed.");
          error.statusCode = result.status || 400;
          error.code = result.code;
          return reject(error);
        }
        resolve(result);
      } catch (error) {
        reject(new Error(Buffer.concat(stderr).toString("utf8") || error.message));
      }
    });
    child.stdin.end(JSON.stringify({ root: repoRoot, operation, config, payload }));
  });
}

// Serialize Save calls, so two browser tabs cannot pass the same revision check.
let saving = Promise.resolve();
function save(config, payload) {
  const result = saving.then(() => bridge("save", config, payload));
  saving = result.catch(() => {});
  return result;
}

const server = createServer(async (req, res) => {
  const url = new URL(req.url || "/", `http://${req.headers.host || "localhost"}`);
  try {
    if (req.method === "GET" && url.pathname === "/api/state") {
      const config = await configuration();
      const result = await bridge("state", config);
      return send(res, 200, { ...result, context: JSON.stringify(config) });
    }
    if (req.method === "POST" && ["/api/preview", "/api/save"].includes(url.pathname)) {
      if (req.headers.origin && req.headers.origin !== url.origin) {
        return send(res, 403, { error: "Use Marker from its own browser origin." });
      }
      const payload = await readJson(req);
      const config = await configuration();
      const context = JSON.stringify(config);
      if (payload.context !== context) {
        return send(res, 409, { error: "Marker page/window changed. Reload before editing." });
      }
      if (typeof payload.revision !== "string") throw new Error("Missing page revision.");
      const result = url.pathname === "/api/save"
        ? await save(config, payload) : await bridge("preview", config, payload);
      return send(res, 200, result);
    }
    if (url.pathname.startsWith("/api/")) return send(res, 404, { error: "Unknown endpoint." });
    if (req.method !== "GET" && req.method !== "HEAD") return send(res, 405, { error: "Method not allowed." });
    const filename = url.pathname === "/" ? "index.html" : decodeURIComponent(url.pathname.slice(1));
    const full = path.resolve(publicRoot, filename);
    if (!full.startsWith(publicRoot + path.sep)) return send(res, 403, { error: "Invalid path." });
    const body = await readFile(full);
    send(res, 200, req.method === "HEAD" ? "" : body, mime[path.extname(full)] || "application/octet-stream");
  } catch (error) {
    send(res, error.statusCode || (error.code === "ENOENT" ? 404 : 400), { error: error.message, code: error.code });
  }
});

server.on("error", error => { console.error(error.message); process.exit(1); });
server.listen(port, host, () => console.log(`Marker: http://${host}:${server.address().port}`));
