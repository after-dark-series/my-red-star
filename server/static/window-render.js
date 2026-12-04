'use strict';
// Mode selection saves XML; opening the parent chooser alone never changes it.
for (const workspace of document.querySelectorAll('[data-source-url], [data-source-choice-url]')) {
  const chooser = !!workspace.dataset.sourceChoiceUrl;
  const url = workspace.dataset.sourceChoiceUrl || workspace.dataset.sourceUrl;
  const status = workspace.querySelector('[data-source-status]');
  const overlay = document.querySelector('[data-workspace-loading]');
  const label = overlay?.querySelector('[data-workspace-loading-message]') || status;
  const pending = new Set((workspace.dataset.readyParts || '').split(' ').filter(Boolean));
  let busy = !chooser, leaving = false;
  function lock(value, text) {
    busy = value; workspace.inert = value;
    workspace.setAttribute('aria-busy', String(value));
    if (overlay) overlay.hidden = !value;
    if (chooser) status.hidden = !value;
    if (text) label.textContent = text;
  }
  document.addEventListener('window-workspace-ready', event => {
    pending.delete(event.detail);
    if (!pending.size && !leaving) lock(false);
  });
  for (const link of workspace.querySelectorAll('[data-workspace-chooser]')) link.addEventListener('click', event => {
    const check = new Event('window-render-opening', {cancelable:true});
    document.dispatchEvent(check);
    if (busy || check.defaultPrevented) event.preventDefault();
  });
  async function read(response) {
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.error === 'string' ? data.error : data.error?.message || data.detail);
    return data;
  }
  for (const link of workspace.querySelectorAll('[data-source-mode]')) link.addEventListener('click', async event => {
    event.preventDefault();
    if (busy) return;
    const check = new Event('window-render-opening', {cancelable:true});
    document.dispatchEvent(check);
    if (check.defaultPrevented) return;
    leaving = true;
    const target = link.dataset.sourceMode === 'layers' ? 'Layers' : 'Composition';
    lock(true, `Přepínám na ${target} a ukládám do XML…`);
    document.dispatchEvent(new Event('window-source-leaving'));
    try {
      const state = await read(await fetch(url));
      if (state.mode !== link.dataset.sourceMode) {
        await read(await fetch(url, {method:'PATCH', headers:{'Content-Type':'application/json'},
          body:JSON.stringify({revision:state.revision, mode:link.dataset.sourceMode})}));
      }
      label.textContent = `Načítám ${target}…`;
      window.location.assign(link.href);
    } catch (error) {
      leaving = false; lock(false);
      status.hidden = false; status.textContent = error.message; status.classList.add('error');
      document.dispatchEvent(new Event('window-source-resume'));
    }
  });
  // A browser-history snapshot must re-read the current XML and job state.
  window.addEventListener('pageshow', event => { if (event.persisted) window.location.reload(); });
}
