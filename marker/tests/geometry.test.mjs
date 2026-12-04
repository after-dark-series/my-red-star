import test from "node:test";
import assert from "node:assert/strict";
import { pagePoint, moveTransform, scaleTransform } from "../public/geometry.js";

test("cropped window and CSS zoom map to page pixels", () => {
  assert.deepEqual(pagePoint({ clientX: 200, clientY: 150 },
    { left: 100, top: 50, width: 400, height: 350 }, [800, 700], [80, 90, 880, 790]), { x: 280, y: 290 });
});
test("drag retains the grab offset and scale", () => {
  assert.deepEqual(moveTransform({ position: [-50, 30], scale: 0.45 },
    { x: 120, y: 200 }, { x: 130, y: 180 }), { position: [-40, 10], scale: 0.45 });
});
test("scale uses the anchor and preserves a nonuniform aspect ratio", () => {
  assert.deepEqual(scaleTransform({ position: [20, 40], scale: [0.5, 0.75] },
    { x: 120, y: 140 }, { x: 220, y: 240 }), { position: [20, 40], scale: [1, 1.5] });
});
test("dragging across the anchor never makes scale zero or negative", () => {
  const value = scaleTransform({ position: [20, 40], scale: 1 },
    { x: 120, y: 140 }, { x: -20, y: -40 });
  assert.ok(value.scale > 0);
});

test("moving and scaling preserve rotation", () => {
  const initial = { position: [10, 10], scale: 1, rotation_deg: 37 };
  assert.equal(moveTransform(initial, { x: 20, y: 20 }, { x: 40, y: 30 }).rotation_deg, 37);
  assert.equal(scaleTransform(initial, { x: 20, y: 20 }, { x: 40, y: 30 }).rotation_deg, 37);
});
