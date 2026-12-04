import { pagePoint, moveTransform, scaleTransform } from "./geometry.js";

const $ = id => document.getElementById(id);
const imageCanvas = $("imageCanvas"), drawCanvas = $("drawCanvas");
const imageCtx = imageCanvas.getContext("2d"), drawCtx = drawCanvas.getContext("2d");
let state = null, pageImage = null, selected = null, drafts = {}, strokes = [], history = [];
let mode = "move", zoom = 1, fitToWindow = true, fullPage = false, viewport = [0, 0, 1, 1];
let busy = false, gesture = null, previewBusy = false, previewTimer, version = 0;
let dirty = false;

function status(message, error = false) {
  $("status").textContent = message;
  $("status").classList.toggle("error", error);
}
function layer() { return state?.layers.find(item => item.key === selected); }
function transform(item = layer()) {
  return item && (drafts[item.key] || { position: item.position, scale: item.scale, rotation_deg: item.rotation_deg ?? 0 });
}
function scalePair(value) { return Array.isArray(value) ? value : [value, value]; }
function snapshot() {
  history.push(structuredClone({ drafts, strokes }));
  if (history.length > 80) history.shift();
}
function controls() {
  $("saveButton").disabled = busy || !state || !!gesture;
  $("reloadButton").disabled = busy;
  $("undoButton").disabled = busy || !!gesture || !history.length;
  $("clearButton").disabled = busy || !!gesture || !strokes.length;
  $("transformControls").disabled = busy || !layer() || layer().disabled;
  for (const id of ["moveButton", "brushButton", "brushSize", "fitButton", "pageButton", "actualButton"])
    $(id).disabled = busy || !!gesture;
  $("moveButton").setAttribute("aria-pressed", mode === "move");
  $("brushButton").setAttribute("aria-pressed", mode === "brush");
  drawCanvas.style.cursor = busy ? "wait" : mode === "brush" ? "crosshair" : "move";
  const value = transform();
  if (value) {
    $("positionX").value = Number(value.position[0].toFixed(3));
    $("positionY").value = Number(value.position[1].toFixed(3));
    const percent = scalePair(value.scale)[0] * 100;
    $("scaleValue").value = Number(percent.toFixed(3));
    $("scaleRange").max = Math.max(200, Math.ceil(percent));
    $("scaleRange").value = percent;
    $("rotationValue").value = Number(value.rotation_deg.toFixed(3));
    $("rotationRange").min = Math.min(-180, value.rotation_deg);
    $("rotationRange").max = Math.max(180, value.rotation_deg);
    $("rotationRange").value = value.rotation_deg;
  }
}
function listLayers() {
  $("layerList").replaceChildren();
  if (!state.layers.length) $("layerList").textContent = "This window has no layers yet.";
  for (const item of [...state.layers].reverse()) {
    const button = document.createElement("button");
    button.textContent = item.id + (item.disabled ? " (disabled)" : "");
    button.title = item.image;
    button.className = "layer";
    button.setAttribute("aria-pressed", item.key === selected);
    button.disabled = item.disabled || busy;
    button.addEventListener("click", () => {
      if (busy || gesture) return;
      selected = item.key; mode = "move"; listLayers(); controls(); overlay();
    });
    $("layerList").append(button);
  }
}
function resize() {
  if (!state) return;
  viewport = fullPage ? [0, 0, ...state.size] : state.viewport;
  const width = viewport[2] - viewport[0], height = viewport[3] - viewport[1];
  imageCanvas.width = drawCanvas.width = width;
  imageCanvas.height = drawCanvas.height = height;
  if (fitToWindow) zoom = Math.max(0.01, Math.min(1,
    ($("wrap").clientWidth - 36) / width, ($("wrap").clientHeight - 36) / height));
  for (const element of [$("stage"), imageCanvas, drawCanvas]) {
    element.style.width = `${width * zoom}px`;
    element.style.height = `${height * zoom}px`;
  }
  paint();
}
function paint() {
  imageCtx.clearRect(0, 0, imageCanvas.width, imageCanvas.height);
  if (pageImage) imageCtx.drawImage(pageImage, -viewport[0], -viewport[1]);
  overlay();
}
function drawMarks(ctx) {
  ctx.strokeStyle = ctx.fillStyle = "#dc2626";
  ctx.lineCap = ctx.lineJoin = "round";
  for (const stroke of strokes) {
    ctx.lineWidth = stroke.size;
    ctx.beginPath();
    if (stroke.points.length === 1) {
      ctx.arc(stroke.points[0].x, stroke.points[0].y, stroke.size / 2, 0, 2 * Math.PI);
      ctx.fill();
    } else {
      ctx.moveTo(stroke.points[0].x, stroke.points[0].y);
      for (const p of stroke.points.slice(1)) ctx.lineTo(p.x, p.y);
      ctx.stroke();
    }
  }
}
function bounds(item = layer()) {
  if (!item?.bounds) return null;
  const current = transform(item), oldScale = scalePair(item.scale), nextScale = scalePair(current.scale);
  const [x, y] = current.position, [oldX, oldY] = item.position;
  return item.bounds.map((v, i) => i % 2 === 0
    ? x + (v - oldX) * nextScale[0] / oldScale[0]
    : y + (v - oldY) * nextScale[1] / oldScale[1]);
}
function overlay() {
  drawCtx.clearRect(0, 0, drawCanvas.width, drawCanvas.height);
  drawCtx.save();
  drawCtx.translate(-viewport[0], -viewport[1]);
  drawMarks(drawCtx);
  const box = bounds();
  if (mode === "move" && box) {
    drawCtx.strokeStyle = "#2563eb"; drawCtx.lineWidth = 1.5 / zoom;
    drawCtx.setLineDash([5 / zoom, 4 / zoom]);
    drawCtx.strokeRect(box[0], box[1], box[2] - box[0], box[3] - box[1]);
    drawCtx.setLineDash([]); drawCtx.fillStyle = "#2563eb";
    drawCtx.fillRect(box[2] - 6 / zoom, box[3] - 6 / zoom, 12 / zoom, 12 / zoom);
  }
  drawCtx.restore();
}
function point(event) {
  const rect = drawCanvas.getBoundingClientRect();
  return pagePoint(event, rect, [drawCanvas.width, drawCanvas.height], viewport);
}
async function api(endpoint, payload) {
  const response = await fetch(`/api/${endpoint}`, payload ? {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(payload),
  } : { cache: "no-store" });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
  return data;
}
async function decode(url) { const image = new Image(); image.src = url; await image.decode(); return image; }
function payload() { return { revision: state.revision, context: state.context, transforms: drafts }; }
function changed() {
  dirty = true; version++;
  status("Unsaved changes · Save to keep placement and marks.");
  controls(); overlay();
}
function schedulePreview() {
  clearTimeout(previewTimer);
  previewTimer = setTimeout(preview, 50);
}
async function preview() {
  if (busy || previewBusy || !state) return;
  const requestVersion = version;
  previewBusy = true;
  try {
    const data = await api("preview", payload());
    const image = await decode(data.image);
    if (version === requestVersion && !busy) {
      // Keep viewport stable while dragging an unclipped layer.
      state.layers = data.layers; pageImage = image;
      paint();
    }
  } catch (error) {
    if (version === requestVersion) status(error.message, true);
  } finally {
    previewBusy = false;
    if (version !== requestVersion && !busy) schedulePreview();
  }
}
async function load(preserveMarks = false) {
  if (busy) return;
  busy = true; version++; clearTimeout(previewTimer); controls();
  status("Loading XML page layers…");
  try {
    const data = await api("state");
    const image = await decode(data.image);
    state = data; pageImage = image; drafts = {}; history = [];
    if (!preserveMarks) strokes = [];
    if (!data.layers.some(item => item.key === selected && !item.disabled))
      selected = data.layers.find(item => !item.disabled)?.key || null;
    dirty = false;
    $("selectionTitle").textContent = `P${data.page}W${data.window}`;
    resize();
    status(`${data.layers.filter(item => !item.disabled).length} layers · Drag to move, blue corner to scale, Angle to rotate.`);
  } catch (error) { status(error.message, true); }
  finally { busy = false; if (state) listLayers(); controls(); }
}
function annotationPng() {
  const canvas = document.createElement("canvas");
  [canvas.width, canvas.height] = state.size;
  drawMarks(canvas.getContext("2d"));
  return canvas.toDataURL("image/png");
}
async function save() {
  if (busy || !state || gesture) return;
  busy = true; version++; clearTimeout(previewTimer); controls(); listLayers();
  status("Saving placement and annotated page…");
  try {
    const result = await api("save", { ...payload(), annotations: annotationPng() });
    state.revision = result.revision;
    busy = false;
    await load(true);
    status(`Saved ${result.source} · ${result.clean} · ${result.output}`);
  } catch (error) { status(error.message, true); }
  finally { busy = false; controls(); listLayers(); }
}
function updateTransform(value) {
  drafts[selected] = value;
  changed(); schedulePreview();
}
function setScale(percent) {
  const current = transform(), [sx, sy] = scalePair(current.scale);
  const next = percent / 100;
  updateTransform({ ...current, position: [...current.position], scale: Array.isArray(current.scale) ? [next, sy * next / sx] : next });
}

drawCanvas.addEventListener("pointerdown", event => {
  if (busy || !state || gesture || event.button !== 0) return;
  event.preventDefault(); drawCanvas.focus();
  const p = point(event), box = bounds();
  if (mode === "brush") {
    snapshot();
    const stroke = { size: Number($("brushSize").value), points: [p] };
    strokes.push(stroke);
    gesture = { type: "brush", pointer: event.pointerId, stroke };
  } else {
    const handle = box && Math.hypot(p.x - box[2], p.y - box[3]) < 14 / zoom;
    if (!handle) {
      // Prefer the selected layer in overlaps; the list can select covered layers.
      const hit = item => { const b = bounds(item); return !item.disabled && b && p.x >= b[0] && p.x <= b[2] && p.y >= b[1] && p.y <= b[3]; };
      const target = layer() && hit(layer()) ? layer() : [...state.layers].reverse().find(hit);
      if (!target) return;
      selected = target.key;
    }
    snapshot();
    gesture = { type: handle ? "scale" : "move", pointer: event.pointerId,
      start: p, initial: structuredClone(transform()) };
    listLayers();
  }
  drawCanvas.setPointerCapture(event.pointerId); controls(); overlay();
});
drawCanvas.addEventListener("pointermove", event => {
  if (!gesture || gesture.pointer !== event.pointerId) return;
  const p = point(event);
  if (gesture.type === "brush") {
    const samples = event.getCoalescedEvents?.() || [];
    for (const sample of samples.length ? samples : [event]) gesture.stroke.points.push(point(sample));
    changed();
  } else if (gesture.type === "move") {
    updateTransform(moveTransform(gesture.initial, gesture.start, p));
  } else {
    updateTransform(scaleTransform(gesture.initial, gesture.start, p));
  }
});
function finish(event) {
  if (!gesture || gesture.pointer !== event.pointerId) return;
  const pointer = gesture.pointer;
  gesture = null;
  if (drawCanvas.hasPointerCapture(pointer)) drawCanvas.releasePointerCapture(pointer);
  changed(); schedulePreview();
}
for (const name of ["pointerup", "pointercancel", "lostpointercapture"]) drawCanvas.addEventListener(name, finish);
drawCanvas.addEventListener("keydown", event => {
  if (busy || !layer() || mode !== "move" || gesture) return;
  const shifts = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
  if (!shifts[event.key]) return;
  event.preventDefault(); snapshot();
  const current = transform(), multiplier = event.shiftKey ? 10 : 1;
  updateTransform({ ...current, position: current.position.map((v, i) => v + shifts[event.key][i] * multiplier), scale: current.scale });
});
for (const [id, index] of [["positionX", 0], ["positionY", 1]]) $(id).addEventListener("change", () => {
  if (!layer() || busy) return;
  const value = Number($(id).value);
  if (!Number.isFinite(value) || $(id).value === "") return controls();
  snapshot(); const next = structuredClone(transform()); next.position[index] = value; updateTransform(next);
});
$("scaleValue").addEventListener("change", () => {
  if (!layer() || busy) return;
  const value = Number($("scaleValue").value);
  if (!Number.isFinite(value) || value < 0.1 || value > 2000) return controls();
  snapshot(); setScale(value);
});
$("scaleRange").addEventListener("input", () => { if (!busy && layer()) { snapshot(); setScale(Number($("scaleRange").value)); } });
for (const [id, event] of [["rotationValue", "change"], ["rotationRange", "input"]]) {
  $(id).addEventListener(event, () => {
    if (busy || !layer() || layer().disabled) return;
    const angle = Number($(id).value);
    if (!Number.isFinite(angle) || $(id).value === "") return controls();
    snapshot(); updateTransform({ ...transform(), rotation_deg: angle });
  });
}
$("undoButton").addEventListener("click", () => {
  if (busy || gesture || !history.length) return;
  ({ drafts, strokes } = history.pop()); changed(); schedulePreview();
});
$("clearButton").addEventListener("click", () => { if (!busy && !gesture) { snapshot(); strokes = []; changed(); } });
$("reloadButton").addEventListener("click", () => load());
$("saveButton").addEventListener("click", save);
$("moveButton").addEventListener("click", () => { mode = "move"; controls(); overlay(); });
$("brushButton").addEventListener("click", () => { mode = "brush"; controls(); overlay(); });
$("fitButton").addEventListener("click", () => { fullPage = false; fitToWindow = true; resize(); });
$("pageButton").addEventListener("click", () => { fullPage = true; fitToWindow = true; resize(); });
$("actualButton").addEventListener("click", () => { fitToWindow = false; zoom = 1; resize(); });
window.addEventListener("beforeunload", event => { if (dirty) { event.preventDefault(); event.returnValue = ""; } });
new ResizeObserver(() => { if (fitToWindow) resize(); }).observe($("wrap"));
controls(); load();
