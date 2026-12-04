// Exercise the actual client event handlers without a browser or DOM dependency.
import test from "node:test";
import assert from "node:assert/strict";

class Element {
  constructor(id = "") {
    this.id = id; this.style = {}; this.children = []; this.listeners = {};
    this.value = "7"; this.clientWidth = 500; this.clientHeight = 500;
    this.width = 100; this.height = 80; this.textContent = "";
    this.classList = { toggle() {} }; this.attributes = {};
    this.context = { rectangleCount: 0, clearRect() {}, drawImage() {}, save() {}, restore() {},
      translate() {}, beginPath() {}, arc() {}, fill() {}, moveTo() {}, lineTo() {}, stroke() {},
      setLineDash() {}, fillRect() {}, strokeRect() { this.rectangleCount++; } };
  }
  addEventListener(name, callback) { (this.listeners[name] ||= []).push(callback); }
  async emit(name, values = {}) {
    for (const callback of this.listeners[name] || []) await callback({ preventDefault() {}, ...values });
  }
  setAttribute(name, value) { this.attributes[name] = value; }
  replaceChildren() { this.children = []; }
  append(child) { this.children.push(child); }
  getContext() { return this.context; }
  getBoundingClientRect() { return { left: 0, top: 0, width: Number.parseFloat(this.style.width) || 100, height: Number.parseFloat(this.style.height) || 80 }; }
  focus() {}
  setPointerCapture(id) { this.pointer = id; }
  hasPointerCapture(id) { return this.pointer === id; }
  releasePointerCapture() { this.pointer = null; }
  toDataURL() { return "data:image/png;base64,test-overlay"; }
}
const pause = () => new Promise(resolve => setTimeout(resolve, 10));
async function until(condition) {
  for (let count = 0; count < 150; count++) { if (condition()) return; await pause(); }
  assert.fail("Client did not reach the expected state");
}

test("client rotation, drag, scaling and marks remain drafts until explicit Save", async () => {
  const elements = new Map(), created = [], calls = [];
  const get = id => { if (!elements.has(id)) elements.set(id, new Element(id)); return elements.get(id); };
  let saved = { position: [10, 10], scale: 1, rotation_deg: 0 }, revision = "before";
  function state(transform = saved) {
    return { revision, context: "6/1", page: 6, window: 1,
      size: [100, 80], viewport: [0, 0, 100, 80], image: "mock-image",
      layers: [{ key: "0", id: "blue", image: "04_objects/blue.png", disabled: false,
        ...transform, bounds: [transform.position[0], transform.position[1],
          transform.position[0] + 30 * transform.scale, transform.position[1] + 30 * transform.scale] }] };
  }
  globalThis.document = { getElementById: get, createElement: tag => { const item = new Element(tag); created.push(item); return item; } };
  globalThis.window = new Element();
  globalThis.ResizeObserver = class { observe() {} };
  globalThis.Image = class { async decode() {} };
  globalThis.fetch = async (url, options = {}) => {
    const body = options.body ? JSON.parse(options.body) : null;
    calls.push({ url, body });
    let data;
    if (url === "/api/save") {
      saved = structuredClone(body.transforms["0"]); revision = "after";
      data = { revision, source: "render/page6.py", clean: "06_print/page6.png", output: "06_print/output.png" };
    } else data = state(body?.transforms["0"] || saved);
    return { ok: true, async json() { return data; } };
  };
  await import("../public/app.js");
  await until(() => get("selectionTitle").textContent.includes("P6W1"));
  const canvas = get("drawCanvas");
  await canvas.emit("pointerdown", { button: 0, pointerId: 1, clientX: 15, clientY: 15 });
  await canvas.emit("pointermove", { pointerId: 1, clientX: 25, clientY: 35 });
  await canvas.emit("pointerup", { pointerId: 1 });
  await until(() => calls.some(call => call.url === "/api/preview"));
  assert.deepEqual(calls.findLast(call => call.url === "/api/preview").body.transforms["0"], { position: [20, 30], scale: 1, rotation_deg: 0 });
  assert.equal(calls.filter(call => call.url === "/api/save").length, 0);
  get("rotationRange").value = "45";
  await get("rotationRange").emit("input");
  await until(() => calls.findLast(call => call.url === "/api/preview")?.body.transforms["0"].rotation_deg === 45);
  assert.equal(get("rotationValue").value, 45);
  get("rotationValue").value = "60";
  await get("rotationValue").emit("change");
  await get("undoButton").emit("click");
  assert.equal(get("rotationValue").value, 45);
  get("scaleValue").value = "150";
  await get("scaleValue").emit("change");
  await get("brushButton").emit("click");
  await canvas.emit("pointerdown", { button: 0, pointerId: 2, clientX: 50, clientY: 50 });
  await canvas.emit("pointermove", { pointerId: 2, clientX: 60, clientY: 50 });
  await canvas.emit("pointerup", { pointerId: 2 });
  assert.equal(calls.filter(call => call.url === "/api/save").length, 0);
  await get("saveButton").emit("click");
  await until(() => get("status").textContent.startsWith("Saved"));
  const save = calls.find(call => call.url === "/api/save");
  assert.deepEqual(save.body.transforms["0"], { position: [20, 30], scale: 1.5, rotation_deg: 45 });
  assert.equal(save.body.annotations, "data:image/png;base64,test-overlay");
  assert.equal(created.findLast(item => item.id === "canvas").context.rectangleCount, 0, "selection rectangle must not become an annotation");
  assert.equal(get("saveButton").disabled, false);
  // Let an already running preview settle before the test process exits.
  await new Promise(resolve => setTimeout(resolve, 100));
});
