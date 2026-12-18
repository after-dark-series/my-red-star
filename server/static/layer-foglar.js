'use strict';
// The saved draft/storyboard is the generation recipe. Generation and explicit selection
// are separate operations; reconnecting never repeats a paid request.
function layerFoglarControls(workspace, url, getState, blocked, refresh, message) {
  const dialog = workspace.querySelector('[data-layer-foglar-review]');
  const status = dialog.querySelector('[data-layer-foglar-status]');
  const use = dialog.querySelector('[data-layer-foglar-use]');
  const keep = dialog.querySelector('[data-layer-foglar-keep]');
  const close = dialog.querySelector('[data-layer-foglar-close]');
  let jobs = [], busy = false, ready = false, selected, timer;
  const reported = new Set();
  const endpoint = url + '/foglar';
  async function read(response) {
    const data = await response.json();
    if (!response.ok) throw new Error(data.error?.message || data.error || data.detail || 'Převod se nepodařil.');
    return data;
  }
  function latest(key) {
    return jobs.filter(job => job.key === key).sort((a, b) => (a.created || '').localeCompare(b.created || '')).at(-1);
  }
  function failureMessage(job) {
    if (/exceeds supported image canvas/.test(job.error || '')) {
      const size = job.error.match(/required (\d+)x(\d+)/);
      const canvas = size ? `potřebné plátno ${size[1]} × ${size[2]} px je` : 'potřebné plátno je';
      return `Převod se nespustil: ${canvas} pro jeden průchod příliš velké. Pro zachování tiskového rozlišení vyžaduje zpracování po dílech s překryvem a následné složení do jednoho PNG. Požadavek nebyl odeslán.`;
    }
    return (job.status === 'interrupted' ? 'Převod byl přerušen. ' : 'Převod selhal. ') + job.error;
  }
  function controls() {
    const locked = busy || blocked();
    use.disabled = keep.disabled = locked || !selected;
    close.disabled = busy;
    refresh();
  }
  async function load() {
    clearTimeout(timer);
    try {
      const state = await read(await fetch(endpoint));
      jobs = state.jobs; ready = true;
      for (const job of jobs) if (['failed', 'interrupted'].includes(job.status) && !reported.has(job.id)
        && latest(job.key) === job && getState()?.layers.some(layer => layer.key === job.key
          && layer.foglar_conversion && (!job.source || layer.image === job.source))) {
        reported.add(job.id); message(failureMessage(job), true);
      }
      controls();
      if (jobs.some(job => job.status === 'running')) timer = setTimeout(load, 1800);
    } catch (error) { message(error.message, true); timer = setTimeout(load, 6000); }
  }
  function show(job) {
    selected = job;
    dialog.querySelector('[data-layer-foglar-name]').textContent = job.name;
    for (const [key, image] of [['source', job.source], ['result', job.image]]) {
      const picture = dialog.querySelector(`[data-layer-foglar-${key}]`);
      picture.src = url + '/image?' + new URLSearchParams({key: job.key, image, max_size: 1200});
    }
    status.textContent = 'Nový návrh. Při použití zachová polohu, velikost a ořez této vrstvy.';
    controls(); dialog.showModal();
  }
  async function convert(key) {
    if (!ready || busy || blocked()) return;
    const current = latest(key);
    if (current?.status === 'ready') { show(current); return; }
    if (jobs.some(job => job.status === 'running')) return;
    busy = true; controls(); message('Generuji vrstvu z draftu a storyboardu…');
    try {
      const result = await read(await fetch(endpoint, {method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({revision: getState().revision, key})}));
      jobs = jobs.filter(job => job.id !== result.job.id).concat(result.job);
      message('Převod běží na serveru. Po dokončení otevři návrh tlačítkem u vrstvy.');
    } catch (error) { message(error.message, true); }
    finally { busy = false; controls(); await load(); }
  }
  async function decide(action) {
    if (!selected || busy || blocked()) return;
    busy = true; controls(); status.textContent = action === 'use' ? 'Ukládám převod do vrstvy…' : 'Ponechávám návrh v knihovně…';
    try {
      await read(await fetch(endpoint + '/' + selected.id, {method: 'PATCH', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({revision: getState().revision, action})}));
      if (action === 'use') { window.location.reload(); return; }
      dialog.close(); selected = null; await load();
    } catch (error) { status.textContent = error.message; }
    finally { busy = false; controls(); }
  }
  use.addEventListener('click', () => decide('use'));
  keep.addEventListener('click', () => decide('keep'));
  close.addEventListener('click', () => { if (!busy) dialog.close(); });
  dialog.addEventListener('cancel', event => { if (busy) event.preventDefault(); });
  for (const image of dialog.querySelectorAll('img')) image.addEventListener('error', () => {
    status.textContent = 'Obrázek návrhu se nepodařilo načíst. Zavři detail a obnov stránku.';
  });
  window.addEventListener('pagehide', () => clearTimeout(timer));
  load();
  return {
    create(key) {
      const button = document.createElement('button'); button.type = 'button'; button.className = 'layer-foglar';
      button.dataset.layerFoglar = key;
      button.addEventListener('click', () => convert(key));
      return button;
    },
    update(button, layer, locked) {
      const job = latest(layer.key);
      const pending = job?.status === 'running';
      const review = job?.status === 'ready';
      const failed = ['failed', 'interrupted'].includes(job?.status);
      button.hidden = !layer.foglar_conversion;
      button.disabled = locked || busy || !ready || jobs.some(job => job.status === 'running');
      button.textContent = pending ? 'Foglar · generuje se…' : review ? 'Zobrazit návrh Foglar'
        : failed ? 'Zkusit převod znovu' : layer.creation ? 'Generovat z draftu' : 'Storyboard do Foglaru';
      button.setAttribute('aria-label', button.textContent + ' · ' + layer.name);
      button.title = failed ? job.error
        : locked ? 'Nejdřív ulož nebo zruš změny vrstev.' : review ? 'Prohlédnout nový návrh před použitím.'
          : layer.creation ? 'Placená nová kresba z draftu, storyboardu, stylu a vlastního avatara. Výsledek nejdřív nabídne k prohlédnutí.' : 'Placený převod tohoto PNG. Výsledek nejdřív nabídne k prohlédnutí.';
      let feedback = button.parentElement.querySelector('[data-layer-foglar-feedback]');
      if (!feedback) {
        feedback = document.createElement('p'); feedback.dataset.layerFoglarFeedback = '';
        feedback.className = 'layer-foglar-feedback'; feedback.setAttribute('role', 'status');
        button.after(feedback);
      }
      feedback.hidden = button.hidden || !failed;
      const text = failed ? failureMessage(job) : '';
      if (feedback.textContent !== text) feedback.textContent = text;
    }
  };
}
