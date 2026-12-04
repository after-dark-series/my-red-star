import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { spawn, execFileSync } from "node:child_process";
import { mkdtemp, mkdir, readFile, writeFile, rm, readdir } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const codeRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const python = path.join(codeRoot, ".venv/bin/python");
let root, server, base, initial, original;
const source = `<page id="page6" version="2" width="100" height="80" dpi="300">
<story format="markdown">Story remains unchanged.</story>
<windows><window id="P6W1" version="1"/><window id="P6W2" version="1"/></windows>
<render>
<layer key="blue" window="P6W1" id="blue" image="04_objects/blue.png" x="10" y="10"/>
<layer key="other" window="P6W2" id="other" image="04_objects/blue.png" x="70" y="10"/>
</render></page>`;
async function post(endpoint, data, headers = {}) {
  return fetch(base + endpoint, { method: "POST", headers: { "content-type": "application/json", ...headers }, body: JSON.stringify(data) });
}
function request(extra = {}) { return { context: initial.context, revision: initial.revision, transforms: {}, ...extra }; }
before(async () => {
  root = await mkdtemp(path.join(tmpdir(), "marker-http-"));
  await mkdir(path.join(root, "02_pages"), { recursive: true });
  await mkdir(path.join(root, "artifacts"));
  await mkdir(path.join(root, "04_objects"));
  await writeFile(path.join(root, "02_pages/page6.xml"), source);
  await writeFile(path.join(root, "artifacts/.env"), "MARKER_PAGE=6\nMARKER_WINDOW=2\n");
  execFileSync(python, ["-c", "from PIL import Image; import sys; Image.new('RGBA',(10,10),(0,0,180,255)).save(sys.argv[1])", path.join(root, "04_objects/blue.png")]);
  original = await readFile(path.join(root, "04_objects/blue.png"));
  server = spawn(process.execPath, [path.join(codeRoot, "marker/server.mjs")], {
    env: { ...process.env, PORT: "0", HOST: "127.0.0.1", REPO_ROOT: root, MARKER_PAGE: "page6",
      MARKER_WINDOW: "window1", RENDER_SOURCE: "", PRINT_ROOT: path.join(root, "04_objects") },
    stdio: ["ignore", "pipe", "pipe"],
  });
  base = await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error("Server did not start")), 10000);
    server.stdout.on("data", chunk => {
      const match = /http:\/\/127\.0\.0\.1:\d+/.exec(String(chunk));
      if (match) { clearTimeout(timer); resolve(match[0]); }
    });
    server.on("error", reject);
    server.on("exit", code => { clearTimeout(timer); reject(new Error(`Server exited ${code}`)); });
  });
  const response = await fetch(base + "/api/state");
  initial = await response.json();
  assert.equal(response.status, 200, JSON.stringify(initial));
});
after(async () => {
  if (server && server.exitCode === null) {
    await new Promise(resolve => { server.once("exit", resolve); server.kill(); });
  }
  if (root) await rm(root, { recursive: true, force: true });
});

test("state honors MARKER_PAGE/WINDOW overrides and serves the editor", async () => {
  assert.equal(initial.window, 1);
  assert.equal(initial.source, "02_pages/page6.xml");
  assert.equal(Object.hasOwn(initial, "node"), false);
  assert.deepEqual(JSON.parse(initial.context), { page: "page6", window: "window1", source: "02_pages" });
  assert.deepEqual(initial.layers.map(item => item.id), ["blue"]);
  assert.equal((await fetch(base + "/")).status, 200);
  assert.match((await fetch(base + "/geometry.js")).headers.get("content-type"), /javascript/);
});
test("preview is read-only and rejects another window", async () => {
  const response = await post("/api/preview", request({ transforms: { "0": { position: [20, 25], scale: 2 } } }));
  assert.equal(response.status, 200);
  assert.deepEqual((await response.json()).layers[0].position, [20, 25]);
  assert.equal(await readFile(path.join(root, "02_pages/page6.xml"), "utf8"), source);
  assert.ok(!(await readdir(root)).includes("06_print"));
  const invalid = await post("/api/preview", request({ transforms: { "1": { position: [20, 25], scale: 2 } } }));
  assert.equal(invalid.status, 400);
});
test("save writes XML, clean print and marked print, ignoring PRINT_ROOT=04_objects", async () => {
  const annotations = execFileSync(python, ["-c", `from PIL import Image, ImageDraw
from marker.backend.marker import data_url, png_bytes
im=Image.new('RGBA',(100,80)); ImageDraw.Draw(im).line((5,60,95,60),fill=(220,38,38,255),width=3)
print(data_url(png_bytes(im)))`], { cwd: codeRoot, encoding: "utf8" }).trim();
  const response = await post("/api/save", request({ transforms: { "0": { position: [25, 30], scale: 1 } }, annotations }));
  assert.equal(response.status, 200, await response.clone().text());
  const result = await response.json();
  assert.equal(result.output, "06_print/output.png");
  assert.match(await readFile(path.join(root, "02_pages/page6.xml"), "utf8"), /x="25" y="30"/);
  assert.match(await readFile(path.join(root, "02_pages/page6.xml"), "utf8"), /Story remains unchanged/);
  assert.deepEqual(await readFile(path.join(root, "04_objects/blue.png")), original);
  assert.deepEqual(await readdir(path.join(root, "04_objects")), ["blue.png"]);
  execFileSync(python, ["-c", `from PIL import Image
import sys
from pathlib import Path
root=Path(sys.argv[1]); a=Image.open(root/'06_print/page6.png'); b=Image.open(root/'06_print/output.png')
assert a.getpixel((50,60)) != (220,38,38,255)
assert b.getpixel((50,60)) == (220,38,38,255)`, root]);
  const stale = await post("/api/save", request({ annotations }));
  assert.equal(stale.status, 409);
});
test("save rejects insufficient DPI with a readable 422 and retains XML and both PNGs", async () => {
  const state = await (await fetch(base + "/api/state")).json();
  const names = ["02_pages/page6.xml", "06_print/page6.png", "06_print/output.png"];
  const before = await Promise.all(names.map(name => readFile(path.join(root, name))));
  const response = await post("/api/save", { context: state.context, revision: state.revision,
    transforms: { "0": { position: [25, 30], scale: 2 } }, annotations: "unused: validation precedes publication" });
  assert.equal(response.status, 422);
  const result = await response.json();
  assert.equal(result.code, "print_quality_violation");
  assert.match(result.error, /blue.*150.0 DPI.*300 DPI/);
  assert.match(result.error, /XML zůstalo beze změny/);
  assert.doesNotMatch(result.error, /Traceback/);
  for (let i = 0; i < names.length; i++) assert.deepEqual(await readFile(path.join(root, names[i])), before[i]);
});
test("wrong context and cross-origin writes are rejected", async () => {
  assert.equal((await post("/api/preview", request({ context: "other" }))).status, 409);
  assert.equal((await post("/api/save", request(), { origin: "https://example.org" })).status, 403);
});
