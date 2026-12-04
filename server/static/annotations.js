'use strict';
// Review marks use page coordinates and their own storage; never layer Save.
for (const dialog of document.querySelectorAll('[data-marker-url]')) {
  const open = document.querySelector('[data-marker-open]');
  const svg = dialog.querySelector('svg'), image = svg.querySelector('image');
  const group = dialog.querySelector('[data-marker-strokes]');
  const status = dialog.querySelector('[data-marker-status]');
  const note = dialog.querySelector('[data-marker-note]');
  const save = dialog.querySelector('[data-marker-save]');
  const undo = dialog.querySelector('[data-marker-undo]');
  const clear = dialog.querySelector('[data-marker-clear]');
  const reload = dialog.querySelector('[data-marker-reload]');
  const url = dialog.dataset.markerUrl;
  const workspace = dialog.closest('.window-reader');
  const visibility = visibilityPreview(workspace, url.replace(/\/annotations$/, ''), workspace.dataset.workspace);
  let state, view, strokes = [], active, dirty = false, busy = false, ready = false, sourceURL;
  function message(text, error = false) {
    status.textContent = text; status.classList.toggle('error', error);
  }
  function controls() {
    const pending = workspace.dataset.layerDrafts === 'true' || workspace.dataset.layerPreviewBusy === 'true';
    open.disabled = pending;
    open.title = pending ? 'Nejdřív ulož nebo zruš změny vrstev.' : '';
    save.disabled = busy || !ready || !dirty;
    undo.disabled = clear.disabled = busy || !ready || !strokes.length;
    note.disabled = busy || !ready;
    svg.classList.toggle('marker-ready', ready && !busy);
  }
  function paint() {
    group.replaceChildren();
    for (const stroke of strokes) {
      const line = document.createElementNS('http://www.w3.org/2000/svg', 'polyline');
      const points = stroke.points.length === 1 ? [stroke.points[0], stroke.points[0]] : stroke.points;
      line.setAttribute('points', points.map(p => p.join(',')).join(' '));
      line.setAttribute('fill', 'none'); line.setAttribute('stroke', '#e11923');
      line.setAttribute('stroke-width', stroke.width);
      line.setAttribute('stroke-linecap', 'round'); line.setAttribute('stroke-linejoin', 'round');
      group.append(line);
    }
    controls();
  }
  async function read(response) {
    const result = await response.json();
    if (!response.ok) {
      if (response.status === 409) reload.hidden = false;
      throw new Error(result.error?.message || result.error || result.detail || 'Marker se nepodařilo načíst.');
    }
    return result;
  }
  open.addEventListener('click', async () => {
    dialog.showModal();
    if (dirty || busy) return; // Keep unsaved work when the drawer is reopened.
    busy = true; ready = false; controls(); message('Načítám aktuální náhled okna…');
    try {
      view = visibility.snapshot();
      state = await read(await fetch(url + '?' + new URLSearchParams({view:JSON.stringify(view)})));
      const [x0, y0, x1, y1] = state.bounds;
      svg.setAttribute('viewBox', `${x0} ${y0} ${x1-x0} ${y1-y0}`);
      // The server sends only the window crop. Keep its page registration so
      // strokes retain the same coordinates at every phone size.
      image.setAttribute('x', Math.floor(x0)); image.setAttribute('y', Math.floor(y0));
      image.setAttribute('width', Math.ceil(x1)-Math.floor(x0));
      image.setAttribute('height', Math.ceil(y1)-Math.floor(y0));
      image.setAttribute('preserveAspectRatio', 'none');
      const response = await fetch(url + '/source?' + new URLSearchParams({revision:state.revision,view:JSON.stringify(view)}));
      if (!response.ok) { await read(response); return; }
      const next = URL.createObjectURL(await response.blob());
      try { const img = new Image(); img.src = next; await img.decode(); }
      catch (error) { URL.revokeObjectURL(next); throw error; }
      image.setAttribute('href', next);
      if (sourceURL) URL.revokeObjectURL(sourceURL);
      sourceURL = next;
      strokes = !state.stale && state.annotation ? structuredClone(state.annotation.strokes) : [];
      note.value = !state.stale && state.annotation ? state.annotation.note : '';
      reload.hidden = true;
      ready = true; paint();
      message(state.stale ? 'Podklad se změnil. Starší označení zůstalo uložené odděleně; teď můžeš označit novou verzi.'
        : 'Prstem nebo myší označ místo k úpravě. Potom klepni na Uložit označení.');
    } catch (error) { message(error.message, true); }
    finally { busy = false; controls(); }
  });
  dialog.querySelector('[data-marker-close]').addEventListener('click', () => dialog.close());
  reload.addEventListener('click', () => { dirty = false; reload.hidden = true; dialog.close(); open.click(); });
  function point(event) {
    const matrix = svg.getScreenCTM();
    if (!matrix) return null;
    const p = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
    const [x0,y0,x1,y1] = state.bounds;
    if (!active && (p.x < x0 || p.x > x1 || p.y < y0 || p.y > y1)) return null;
    return [Math.max(x0, Math.min(x1, Math.round(p.x))), Math.max(y0, Math.min(y1, Math.round(p.y)))];
  }
  function count() { return strokes.reduce((sum, stroke) => sum + stroke.points.length, 0); }
  svg.addEventListener('pointerdown', event => {
    if (!ready || busy || active || event.button !== 0) return;
    const p = point(event); if (!p) return;
    if (count() >= 1500 || strokes.length >= 100) { message('Dosáhl jsi limitu tahů. Ulož označení nebo odeber tah.', true); return; }
    event.preventDefault(); svg.setPointerCapture(event.pointerId);
    const matrix = svg.getScreenCTM();
    const stroke = {width:Math.max(1, Math.min(30, Math.round(3 / Math.hypot(matrix.a, matrix.b)))), points:[p]};
    strokes.push(stroke); active = {id:event.pointerId, stroke}; dirty = true; paint();
    message('Neuložené označení.');
  });
  svg.addEventListener('pointermove', event => {
    if (!active || active.id !== event.pointerId) return;
    event.preventDefault(); const p = point(event), last = active.stroke.points.at(-1);
    if (p && count() < 1500 && Math.hypot(p[0]-last[0], p[1]-last[1]) >= 2) {
      active.stroke.points.push(p); paint();
    }
  });
  function finish(event) { if (active?.id === event.pointerId) active = null; }
  svg.addEventListener('pointerup', finish);
  svg.addEventListener('pointercancel', finish);
  svg.addEventListener('lostpointercapture', finish);
  dialog.addEventListener('close', () => { active = null; });
  undo.addEventListener('click', () => { strokes.pop(); dirty = true; paint(); message('Neuložené označení.'); });
  clear.addEventListener('click', () => { strokes = []; dirty = true; paint(); message('Označení vymazáno v návrhu. Uložením potvrdíš prázdnou vrstvu.'); });
  note.addEventListener('input', () => { dirty = true; controls(); });
  save.addEventListener('click', async () => {
    if (!ready || busy || !dirty) return;
    busy = true; controls(); message('Ukládám samostatnou vrstvu označení…');
    try {
      const result = await read(await fetch(url, {method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({revision:state.revision, previous:state.annotation?.id || null, strokes, note:note.value, view})}));
      state.annotation = result; dirty = false;
      message('Označení uloženo pro asistenta. Obrázek i tisk zůstaly beze změny.');
    } catch (error) { message(error.message, true); }
    finally { busy = false; controls(); }
  });
  window.addEventListener('beforeunload', event => { if (dirty) { event.preventDefault(); event.returnValue = ''; } });
  document.addEventListener('window-layer-draft-state', controls);
  controls();
}
