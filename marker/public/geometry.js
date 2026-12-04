// Canvas CSS zoom and viewport crop never change page-space coordinates.
export function pagePoint(event, rect, canvasSize, viewport) {
  return { x: viewport[0] + (event.clientX - rect.left) * canvasSize[0] / rect.width,
    y: viewport[1] + (event.clientY - rect.top) * canvasSize[1] / rect.height };
}

export function moveTransform(initial, start, point) {
  return { ...initial, position: [initial.position[0] + point.x - start.x,
    initial.position[1] + point.y - start.y], scale: initial.scale };
}

export function scaleTransform(initial, start, point) {
  const [x, y] = initial.position;
  const dx = start.x - x, dy = start.y - y;
  const ratio = Math.max(0.01, Math.min(20,
    ((point.x - x) * dx + (point.y - y) * dy) / Math.max(1, dx * dx + dy * dy)));
  return { ...initial, position: [...initial.position], scale: Array.isArray(initial.scale)
    ? initial.scale.map(value => value * ratio) : initial.scale * ratio };
}
