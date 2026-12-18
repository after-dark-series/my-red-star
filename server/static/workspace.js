'use strict';
// A client of the existing OpenAPI operations; no content or placement rules here.
// Page planning remains separate; composition has only the carousel action below.
for (const panel of document.querySelectorAll('.action-panel[data-plan-url]')) {
  const buttons = [...panel.querySelectorAll('button[data-action]')];
  let busy = false;
  for (const button of buttons) button.addEventListener('click', async () => {
    if (busy) return;
    const dry = button.dataset.action.endsWith('-dry');
    const output = panel.querySelector('.feedback');
    const details = panel.querySelector('.response');
    busy = true; buttons.forEach(b => b.disabled = true);
    panel.setAttribute('aria-busy', 'true');
    output.hidden = false; output.classList.remove('error'); details.hidden = true;
    output.textContent = dry ? 'Připravuji zadání…' : 'Plánuji okna…';
    try {
      const response = await fetch(panel.dataset.planUrl, {method:'POST',
        headers:{'Content-Type':'application/json'}, body:JSON.stringify({dry_run:dry})});
      const type = response.headers.get('content-type') || '';
      const result = type.includes('json') ? await response.json() : null;
      if (!response.ok) {
        const error = result?.error;
        throw new Error(typeof error === 'string' ? error : error?.message || result?.detail || `Operace selhala (${response.status}).`);
      }
      if (dry) {
        output.textContent = 'Zadání je připravené. Generování nebylo spuštěno.';
        details.hidden = false;
        details.querySelector('pre').textContent = JSON.stringify(result, null, 2);
      } else window.location.reload();
    } catch (error) {
      output.classList.add('error');
      output.textContent = error instanceof TypeError
        ? 'Spojení bylo přerušeno. Operace může na serveru pokračovat. Před opakováním obnovte stránku a ověřte výsledek.'
        : error.message;
    } finally {
      busy = false; buttons.forEach(b => b.disabled = false); panel.removeAttribute('aria-busy');
    }
  });
}

// Native lazy loading may fetch far beyond a horizontal carousel on iOS.
// Observe its actual viewport, and leave closed tool drawers entirely unloaded.
const thumbnailObservers = new WeakMap();
function lazyThumbnail(image, source, track) {
  image.decoding = 'async'; image.loading = 'lazy'; image.fetchPriority = 'low';
  if (image.getAttribute('src') === source || image.dataset.thumbnailSrc === source) return;
  image.dataset.thumbnailSrc = source;
  let observer = thumbnailObservers.get(track);
  if (!observer) {
    observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        const img = entry.target;
        img.src = img.dataset.thumbnailSrc; delete img.dataset.thumbnailSrc;
        observer.unobserve(img);
      }
    }, {root: track, rootMargin: '0px 40px'});
    thumbnailObservers.set(track, observer);
  }
  observer.observe(image);
}
document.addEventListener('toggle', () => {
  for (const image of document.querySelectorAll('img[data-detail-src]')) {
    let parent = image.parentElement, hidden = false;
    while (parent) {
      if (parent.tagName === 'DETAILS' && !parent.open) { hidden = true; break; }
      parent = parent.parentElement;
    }
    if (!hidden) { image.src = image.dataset.detailSrc; delete image.dataset.detailSrc; }
  }
}, true);

const reader = document.querySelector('.reader');
const desktopWindow = matchMedia('(min-width: 760px) and (hover: hover) and (pointer: fine)');
if (reader) {
  const layout = () => reader.classList.toggle('window-desktop', desktopWindow.matches);
  layout(); desktopWindow.addEventListener('change', layout);
  for (const button of reader.querySelectorAll('[data-tools-close]')) {
    button.addEventListener('click', () => {
      const drawer = button.closest('.reader-details');
      drawer.open = false;
      drawer.querySelector('summary').focus({preventScroll: true});
    });
  }
  reader.querySelector('.page-picker').addEventListener('change', event => {
    window.location.assign(event.target.value);
  });
  document.addEventListener('keydown', event => {
    const details = reader.querySelector('.reader-details');
    if (event.key === 'Escape') details.open = false;
    if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || details.open ||
        document.querySelector('.reference-preview:not([hidden])') ||
        event.target.closest('input,select,textarea,button,[contenteditable]')) return;
    const direction = {ArrowLeft: 'prev', ArrowRight: 'next'}[event.key];
    const link = direction && reader.querySelector(`a[rel="${direction}"]`);
    if (link) {
      event.preventDefault();
      window.location.assign(link.href);
    }
  });
  document.addEventListener('click', event => {
    const details = reader.querySelector('.reader-details');
    if (!details.contains(event.target)) details.open = false;
  });
}

function fitWindowCarousel(track, stage, proof) {
  if (!track) return;
  if (desktopWindow.matches) {
    for (const card of track.children) {
      const img = card.querySelector('img');
      if (!img) continue;
      const ratio = img.naturalWidth && img.naturalHeight ? img.naturalWidth / img.naturalHeight : 1;
      card.style.setProperty('--desktop-card-width', `${Math.max(160, Math.min(320, 128 * ratio))}px`);
    }
    return;
  }
  if (document.body.dataset.profile !== 'iphone') return;
  if (proof && stage) {
    const svg = proof.ownerSVGElement, bounds = svg.viewBox.baseVal;
    svg.style.setProperty('--phone-proof-width', `${stage.clientHeight * bounds.width / bounds.height}px`);
  }
  const height = Math.max(1, track.clientHeight - 9);
  // Thin horizon PNGs still need a bounded card and reachable next layers.
  const maxCardWidth = Math.max(140, Math.min(320, track.clientWidth - 24));
  let minimumCardHeight = 0;
  for (const card of track.children) {
    const img = card.querySelector('img');
    if (!img) continue;
    const ratio = img.naturalWidth && img.naturalHeight ? img.naturalWidth / img.naturalHeight : 1;
    const thumbnail = card.querySelector('.layer-thumbnail');
    const controls = [...card.children].filter(child => child !== thumbnail);
    const gaps = (parseFloat(getComputedStyle(card).rowGap) || 0) * controls.length;
    const controlsHeight = controls.reduce((sum, child) => sum + child.offsetHeight, 0);
    minimumCardHeight = Math.max(minimumCardHeight, controlsHeight + gaps + 41);
    const artworkHeight = Math.max(1, height - gaps - controlsHeight);
    card.style.setProperty('--phone-card-width', `${Math.min(maxCardWidth, Math.max(140, artworkHeight * ratio))}px`);
    card.style.setProperty('--phone-card-height', `${height}px`);
  }
  const workspace = track.closest('[data-workspace="layers"]');
  if (workspace) workspace.style.setProperty('--phone-layer-min-height',
    `${minimumCardHeight + (workspace.querySelector('.carousel-header')?.offsetHeight || 0)}px`);
}

// Placement drafts use Save; visibility checkboxes autosave independently.
for (const editor of document.querySelectorAll('[data-layers-url]')) {
  const url = editor.dataset.layersUrl;
  const windowBase=editor.dataset.windowBase || url.replace(/\/layers$/, '');
  const styleContext=editor.closest('.window-reader').dataset.windowStyle;
  const visibility=visibilityPreview(editor.closest('.window-reader'),styleContext ? url : windowBase,'layers');
  const drawer = editor.closest('.reader-details');
  const form = editor.querySelector('form');
  const fieldset = form.querySelector('fieldset');
  const status = editor.querySelector('.layer-status');
  const descriptionToggle = editor.closest('.window-reader').querySelector('[data-description-toggle]');
  const picker = editor.querySelector('#layer-picker');
  const style = editor.querySelector('#layer-style');
  const image = editor.querySelector('#layer-image');
  const visible = editor.querySelector('#layer-visible');
  const brightnessPanel = editor.querySelector('[data-layer-brightness-panel]');
  const brightnessPicker = brightnessPanel.querySelector('#layer-brightness-picker');
  const brightness = brightnessPanel.querySelector('#layer-brightness');
  const brightnessValue = brightnessPanel.querySelector('[data-layer-brightness-value]');
  const brightnessNeutral = brightnessPanel.querySelector('[data-layer-brightness-neutral]');
  const brightnessSave = brightnessPanel.querySelector('[data-layer-brightness-save]');
  // Keep the small, modeless control outside the tools drawer so the proof stays visible.
  editor.closest('.window-reader').append(brightnessPanel);
  const fields = Object.fromEntries(['x', 'y', 'scale', 'rotation'].map(k => [k, editor.querySelector('#layer-' + k)]));
  const save = editor.querySelector('[data-layer-save]');
  const reset = editor.querySelector('[data-layer-reset]');
  const carousel = document.querySelector('[data-layer-carousel]');
  const track = carousel?.querySelector('.layer-track');
  const inspector = track && referenceInspector(windowBase, track, 'Vrstva stránky');
  const carouselStatus = carousel?.querySelector('.carousel-status');
  const orderToolbar=document.createElement('div');orderToolbar.className='layer-order-toolbar';
  orderToolbar.setAttribute('role','group');orderToolbar.setAttribute('aria-label','Pořadí vrstev');
  const orderTitle=document.createElement('span');orderTitle.textContent='Pořadí vrstev';
  const orderPicker=document.createElement('select');orderPicker.setAttribute('aria-label','Vrstva pro změnu pořadí');
  orderPicker.disabled=true;
  const orderButtons=[[-1,'← Dozadu'],[1,'Dopředu →']].map(([step,title])=>{
    const button=document.createElement('button');button.type='button';button.textContent=title;
    button.disabled=true;
    button.dataset.visibleLayerStep=String(step);
    button.addEventListener('click',()=>moveLayer(orderPicker.value,step));return button;
  });
  orderToolbar.append(orderTitle,orderButtons[0],orderPicker,orderButtons[1]);
  carousel?.querySelector('.carousel-header')?.prepend(orderToolbar);
  orderPicker.addEventListener('change',()=>{picker.value=orderPicker.value;showLayer();});
  const draftActions=carousel?.querySelector('[data-layer-drafts]');
  const draftSave=draftActions?.querySelector('[data-layer-draft-save]');
  const draftReset=draftActions?.querySelector('[data-layer-draft-reset]');
  const cards = new Map();
  const groupCards = new Map();
  const proof = document.querySelector('.window-stage .sheet image');
  const stage = document.querySelector('.window-stage');
  const progress = stage?.querySelector('.preview-progress');
  const retry = stage?.querySelector('[data-preview-retry]');
  const moreLayers=document.createElement('button'); moreLayers.type='button';
  moreLayers.className='layer-scroll-next'; moreLayers.textContent='Další vrstvy ↓'; moreLayers.hidden=true;
  if (track) {
    carousel.append(moreLayers);
    moreLayers.addEventListener('click',()=>track.scrollBy({top:track.clientHeight*.8,behavior:'instant'}));
    track.addEventListener('scroll',updateMoreLayers,{passive:true});
  }
  function updateMoreLayers() {
    moreLayers.hidden=!track || getComputedStyle(track).display!=='grid' || track.scrollHeight<=track.clientHeight+2;
    moreLayers.disabled=!track || track.scrollTop+track.clientHeight>=track.scrollHeight-2;
  }
  function fitCarousel() {
    fitWindowCarousel(track, stage, proof);
    updateMoreLayers();
  }
  if (track) {
    const layoutObserver = new ResizeObserver(fitCarousel);
    layoutObserver.observe(track);
    if (stage) layoutObserver.observe(stage);
  }
  let state, order = [], drafts = new Map(), timer, version = 0, running = false, saving = false, objectURL, baselineLoaded=false, previewError = '';
  const conversion = layerFoglarControls(editor.closest('.window-reader'), windowBase+'/layers', () => state,
    () => !state || running || saving || visibility.saving || !!dirty(), () => { if (state) refreshCarousel(); }, message);
  let draftNotice='';
  draftSave?.addEventListener('click',()=>form.requestSubmit());
  draftReset?.addEventListener('click',()=>reset.click());
  function openBrightness(key = picker.value) {
    if (!state || saving || !state.layers.some(layer => layer.key === key)) return;
    inspector?.hide(); picker.value = key; showLayer(); drawer.open = false;
    if (!brightnessPanel.matches(':popover-open')) brightnessPanel.showPopover();
    brightness.focus({preventScroll:true});
  }
  editor.querySelector('[data-layer-brightness-open]').addEventListener('click', () => openBrightness());
  brightnessPanel.querySelector('[data-layer-brightness-close]').addEventListener('click', () => brightnessPanel.hidePopover());
  brightnessPicker.addEventListener('change', () => { picker.value = brightnessPicker.value; showLayer(); });
  brightness.addEventListener('input', () => {
    if (!state || saving || !brightness.validity.valid) return;
    change({brightness:Number(brightness.value) / 100}, 150);
  });
  brightnessNeutral.addEventListener('click', () => change({brightness:0}, 0));
  brightnessSave.addEventListener('click', () => form.requestSubmit());
  const addLayer = document.createElement('button'); addLayer.type = 'button'; addLayer.className = 'carousel-add';
  addLayer.textContent = '+ Přidat vrstvu';
  addLayer.addEventListener('click', () => {
    if (!state || running || saving || dirty()) return;
    objectLibraryPicker('Přidat vrstvu', async image => {
      saving = true; controls();
      try {
        const response = await fetch(url, {method:'POST', headers:{'Content-Type':'application/json'},
          body:JSON.stringify({revision:state.revision,image})});
        const result = await response.json();
        if (!response.ok) throw new Error(typeof result.error === 'string' ? result.error : result.error?.message || result.detail);
        window.location.reload();
      } finally { saving = false; controls(); }
    });
  });
  // Include disabled variants so a local Layers stack can be configured without AI.
  function editableOrder() {
    return order.filter(key => state.layers.some(layer => layer.key === key && layer.artwork));
  }
  function moveOrder() {
    return editableOrder().filter(key=>{
      const layer=state.layers.find(item=>item.key===key);
      return visibility.enabled(key,!layer.disabled) || layer.lazura || layer.legacy_lazura;
    });
  }
  function moveLayer(key,step) {
    const editable=moveOrder(),index=editable.indexOf(key),target=index+step;
    if (saving || running || visibility.saving || index<0 || target<0 || target>=editable.length) return;
    const from=order.indexOf(key),to=order.indexOf(editable[target]);
    [order[from],order[to]]=[order[to],order[from]];
    picker.value=key;schedulePreview();
  }
  function baselineMessage() {
    return state?.layers.some(layer=>layer.artwork && (layer.legacy_lazura || (!layer.lazura && /^(03_composition|04_objects|05_masks)\//.test(layer.image))))
      ? 'Viditelnost se ukládá automaticky.'
      : 'Toto okno zatím nemá samostatné objektové vrstvy.';
  }
  function previewSize() {
    const bounds = proof.ownerSVGElement.viewBox.baseVal;
    const rect = proof.ownerSVGElement.getBoundingClientRect();
    const fit = Math.min(rect.width / bounds.width, rect.height / bounds.height);
    const pixels = fit * Math.max(bounds.width, bounds.height) * Math.min(window.devicePixelRatio || 1, 2);
    return Math.max(256, Math.min(Number(document.body.dataset.previewMax) || 1800, Math.ceil(pixels / 64) * 64));
  }
  function message(text, error = false) {
    status.textContent = text; status.classList.toggle('error', error);
    if (carouselStatus) {
      carouselStatus.textContent = text; carouselStatus.classList.toggle('error', error);
      carouselStatus.hidden = !error;
    }
  }
  function refreshCarousel() {
    if (!track || !state) return;
    // Every authored raster stays editable, including scene PNGs used as layers.
    const editable = editableOrder().filter(key => {
      const layer=state.layers.find(l=>l.key===key);
      return layer.legacy_lazura || (!layer.lazura && /^(03_composition|04_objects|05_masks)\//.test(layer.image));
    });
    for (const [key, card] of cards) {
      if (!editable.includes(key)) { card.remove(); cards.delete(key); }
    }
    for (const key of editable) {
      const layer = {...state.layers.find(l => l.key === key), ...drafts.get(key)};
      if (!layer.artwork) continue;
      let card = cards.get(key);
      if (!card) {
        card = document.createElement('div'); card.className = 'layer-card';
        card.dataset.layerKey=key;
        const select = document.createElement('button'); select.type = 'button';
        select.className = 'layer-thumbnail'; select.title = layer.name;
        select.setAttribute('aria-label', `Zvětšit vrstvu ${layer.name}`);
        const thumbnail = document.createElement('img'); thumbnail.alt = layer.name;
        thumbnail.loading = 'lazy'; select.append(thumbnail);
        thumbnail.addEventListener('error', () => card.classList.add('image-missing'));
        thumbnail.addEventListener('load', () => { card.classList.remove('image-missing'); fitCarousel(); });
        const label = document.createElement('label');
        const toggle = document.createElement('input'); toggle.type = 'checkbox';
        toggle.setAttribute('aria-label', `Zobrazit vrstvu ${layer.name}`);
        const name = document.createElement('span'); name.textContent = layer.name.replace(/^P\d+W\d+[-_]/, '');
        label.append(toggle, name); card.append(select, label);
        const actions = document.createElement('div'); actions.className = 'layer-card-actions';
        const edit = document.createElement('button'); edit.type = 'button'; edit.textContent = 'Upravit';
        edit.className = 'layer-edit'; edit.setAttribute('aria-label', `Upravit vrstvu ${layer.name}`);
        edit.addEventListener('click', event => {
          event.stopPropagation(); inspector.hide(); picker.value = key; showLayer(); drawer.open = true;
        });
        const remove = document.createElement('button'); remove.type = 'button';
        remove.className = 'layer-delete'; remove.textContent = 'Smazat';
        remove.setAttribute('aria-label', `Smazat vrstvu z XML ${layer.name}`);
        remove.addEventListener('click', () => deleteLayer(key));
        const blueprint=document.createElement('button'); blueprint.type='button'; blueprint.textContent='Draft a storyboard';
        blueprint.addEventListener('click',()=> { if (drafts.size) { message('Nejdřív ulož nebo zruš rozpracované posuny vrstev.',true); return; } window.openCreation(windowBase+'/creation', key); });
        actions.append(edit, blueprint, remove); card.append(actions, conversion.create(key));
        inspector.bind(select, () => ({...state.layers.find(l => l.key === key), ...drafts.get(key)}));
        select.addEventListener('click', () => { picker.value = key; showLayer(); });
        toggle.addEventListener('change', () => {
          picker.value=key; visibility.set([key],toggle.checked).catch(error=>message(error.message,true)); showLayer();
        });
        cards.set(key, card);
      }
      const button = card.querySelector('button'), toggle = card.querySelector('input');
      const thumbnail = card.querySelector('img');
      const source = url + '/image?' + new URLSearchParams({key, image: layer.image, format:'webp'});
      lazyThumbnail(thumbnail, source, track);
      button.setAttribute('aria-pressed', String(picker.value === key));
      button.disabled = saving || running || visibility.saving; toggle.disabled = saving || visibility.saving || dirty() || !visibility.ready || !visibility.has(key); toggle.checked = visibility.enabled(key,!layer.disabled);
      const remove = card.querySelector('.layer-delete');
      card.querySelector('.layer-edit').disabled = saving || running || visibility.saving;
      remove.disabled = saving || running || visibility.saving || dirty();
      remove.title = dirty() ? 'Před smazáním ulož nebo zruš neuložené změny.' : 'Smazat pouze vrstvu z XML; PNG zůstane v projektu';
      conversion.update(card.querySelector('[data-layer-foglar]'), layer, saving || running || visibility.saving || !!dirty());
      card.classList.toggle('layer-off', !visibility.enabled(key,!layer.disabled));
      card.classList.toggle('layer-mask', layer.image.startsWith('05_masks/'));
    }
    arrangeCards(editable);
    track.hidden = false;
    fitCarousel();
  }
  function arrangeCards(editable) {
    // Only adjacent members share a card: never suggest a different paint order.
    const runs = [];
    for (const key of editable) {
      const layer = state.layers.find(item => item.key === key), last = runs.at(-1);
      if (layer.group && last?.name === layer.group && order.indexOf(key)===order.indexOf(last.keys.at(-1))+1) last.keys.push(key);
      else runs.push({name:layer.group, keys:[key]});
    }
    const used = new Set();
    const items=[];
    for (const run of runs) {
      const grouped = run.name && run.keys.length > 1;
      let item = cards.get(run.keys[0]);
      if (grouped) {
        const id = run.keys[0]; used.add(id);
        let group = groupCards.get(id);
        if (!group) {
          group = document.createElement('div'); group.className = 'layer-card layer-group';
          const select = document.createElement('button'); select.type = 'button'; select.className = 'layer-thumbnail';
          const thumbnail = document.createElement('img'); select.append(thumbnail);
          thumbnail.addEventListener('load', fitCarousel);
          const label = document.createElement('label'), toggle = document.createElement('input');
          toggle.type = 'checkbox'; label.append(toggle, document.createElement('span'));
          const details = document.createElement('details'), summary = document.createElement('summary');
          const members = document.createElement('div'); members.className = 'layer-group-members';
          details.append(summary, members); details.addEventListener('toggle', fitCarousel);
          group.append(select, label, details);
          inspector.bind(select, () => ({...state.layers.find(l => l.key === group.layerKeys[0]),
            ...drafts.get(group.layerKeys[0]), name:group.dataset.layerGroup}));
          select.addEventListener('click', () => { picker.value = group.layerKeys[0]; showLayer(); });
          toggle.addEventListener('change', () => {
            visibility.set(group.layerKeys, toggle.checked).catch(error => message(error.message, true));
          });
          groupCards.set(id, group);
        }
        group.layerKeys = run.keys; group.dataset.layerGroup = run.name; group.dataset.layerKey=run.keys[0];
        const first = {...state.layers.find(l => l.key === run.keys[0]), ...drafts.get(run.keys[0])};
        const select = group.querySelector(':scope > button'), toggle = group.querySelector(':scope > label input');
        select.title = run.name; select.setAttribute('aria-label', `Zvětšit skupinu ${run.name}`);
        select.setAttribute('aria-pressed', String(run.keys.includes(picker.value))); select.disabled = saving || running;
        const thumbnail = select.querySelector('img'); thumbnail.alt = run.name;
        lazyThumbnail(thumbnail, url + '/image?' + new URLSearchParams({key:first.key, image:first.image, format:'webp'}), track);
        group.querySelector(':scope > label span').textContent = run.name;
        toggle.setAttribute('aria-label', `Zobrazit skupinu ${run.name}`);
        const enabled = run.keys.map(key => visibility.enabled(key, !state.layers.find(l => l.key === key).disabled));
        toggle.checked = enabled.every(Boolean); toggle.indeterminate = enabled.some(Boolean) && !toggle.checked;
        toggle.disabled = saving || visibility.saving || dirty() || !visibility.ready || run.keys.some(key => !visibility.has(key));
        group.classList.toggle('layer-off', !enabled.some(Boolean));
        const details = group.querySelector(':scope > details');
        details.querySelector('summary').textContent = `Vrstvy (${run.keys.length})`;
        const members = details.querySelector('.layer-group-members');
        for (const [memberIndex, key] of run.keys.entries()) {
          const card = cards.get(key); card.classList.remove('layer-card'); card.classList.add('layer-group-member');
          if (members.children[memberIndex] !== card) members.insertBefore(card, members.children[memberIndex] || null);
        }
        item = group;
      } else {
        item.classList.remove('layer-group-member'); item.classList.add('layer-card');
      }
      items.push(item);
    }
    for (const [id, group] of groupCards) if (!used.has(id)) { group.remove(); groupCards.delete(id); }
    items.push(...track.querySelectorAll('[data-lazura-card]'));
    const positions=new Map(order.map((key,index)=>[key,index]));
    const position=card=>positions.get(card.dataset.layerKey) ?? Infinity;
    items.sort((a,b)=>position(a)-position(b));
    for (const [index,item] of items.entries()) {
      if (track.children[index]!==item) track.insertBefore(item,track.children[index] || null);
    }
  }
  document.addEventListener('window-lazura-cards-updated',event=>{
    if (event.detail.workspace===editor.closest('.window-reader')) refreshCarousel();
  });
  function dirty() { return drafts.size > 0 || (state && order.some((key, i) => key !== state.layers[i].key)); }
  function descriptionLayers() { return state?.layers.filter(layer => layer.description) || []; }
  descriptionToggle?.addEventListener('click', async () => {
    if (running || saving || visibility.saving || dirty()) return;
    const descriptions = descriptionLayers();
    if (!descriptions.length) return;
    const disabled = descriptions.some(layer => !layer.disabled);
    saving = true; controls(); message(disabled ? 'Skrývám text v obrázku…' : 'Zobrazuji text v obrázku…');
    try {
      const response = await fetch(url, {method:'PATCH', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({revision:state.revision, changes:descriptions.map(layer => ({key:layer.key,disabled}))})});
      const result = await response.json();
      if (!response.ok) throw new Error(typeof result.error === 'string' ? result.error : result.error?.message || result.detail || 'Viditelnost textu se nepodařilo uložit.');
      window.location.reload();
    } catch (error) {
      message(error.message + ' Obnov stránku pro načtení aktuálního stavu.', true);
      saving = false; controls();
    }
  });
  async function deleteLayer(key) {
    if (running || saving || dirty()) return;
    const layer = state.layers.find(item => item.key === key);
    if (!layer) return;
    saving = true; controls(); message('Odebírám vrstvu z XML…');
    try {
      const response = await fetch(url + '/image?' + new URLSearchParams({key, revision:state.revision}), {method:'DELETE'});
      const result = await response.json();
      if (!response.ok) throw new Error(typeof result.error === 'string' ? result.error : result.error?.message || result.detail || 'Smazání se nepodařilo.');
      // No drafts are allowed here; reload also refreshes scene references and variants.
      window.location.reload();
    } catch (error) {
      message(error.message, true);
      saving = false; controls();
    }
  }
  function controls() {
    const busy = saving || running || visibility.saving;
    const pending=!!dirty();
    if (descriptionToggle) {
      const descriptions = descriptionLayers();
      descriptionToggle.hidden = !descriptions.length;
      descriptionToggle.disabled = busy || pending || !visibility.ready;
      descriptionToggle.textContent = descriptions.some(layer => !layer.disabled) ? 'Skrýt text v obrázku' : 'Zobrazit text v obrázku';
      descriptionToggle.title = pending ? 'Nejdřív ulož nebo zruš změny vrstev.' : 'Změní pouze zobrazení textu. Zadání scény zůstane uložené.';
    }
    addLayer.disabled = busy || !state || dirty();
    fieldset.disabled = busy;
    for (const panel of document.querySelectorAll('.window-tools .action-panel')) panel.inert = busy;
    stage?.setAttribute('aria-busy', String(busy));
    if (progress) {
      progress.hidden = !busy && !previewError;
      progress.classList.toggle('preview-error', !!previewError && !busy);
      progress.querySelector('[data-preview-message]').textContent = busy
        ? ((saving || visibility.saving) ? 'Ukládám změny…' : 'Aktualizuji náhled…') : previewError;
      retry.hidden = busy || !previewError;
    }
    save.disabled = busy || !!previewError || !dirty(); reset.disabled = busy || !dirty();
    // Slider input remains available during rendering; preview() coalesces rapid changes.
    brightness.disabled = saving || visibility.saving || !state;
    brightnessPicker.disabled = saving || visibility.saving || !state;
    brightnessSave.disabled = save.disabled;
    const light = state && current() ? value().brightness : 0;
    brightness.value = Math.round(light * 100);
    brightnessValue.value = `${light > 0 ? '+' : ''}${Math.round(light * 100)} %`;
    brightness.setAttribute('aria-valuetext', brightnessValue.value);
    brightnessNeutral.disabled = saving || visibility.saving || !light;
    if (draftActions) {
      draftActions.hidden=!pending;
      draftSave.disabled=save.disabled; draftReset.disabled=reset.disabled;
      carousel.classList.toggle('has-layer-drafts',pending);
    }
    const workspace=editor.closest('.window-reader');
    if (workspace) {
      workspace.dataset.layerDrafts=String(pending);workspace.dataset.layerPreviewBusy=String(busy);
      const next=JSON.stringify({dirty:pending,busy});
      if (next!==draftNotice) {
        draftNotice=next;
        document.dispatchEvent(new CustomEvent('window-layer-draft-state',{detail:{dirty:pending,busy}}));
      }
    }
    const editable = state ? moveOrder() : [];
    const orderSelected=editable.includes(picker.value) ? picker.value
      : editable.includes(orderPicker.value) ? orderPicker.value : editable[0];
    setOptions(orderPicker,editable.map((key,i)=>[key,`${i+1}. ${state.layers.find(layer=>layer.key===key).name}`]),orderSelected);
    orderPicker.disabled=busy || !editable.length;
    for(const button of orderButtons) {
      const target=editable.indexOf(orderPicker.value)+Number(button.dataset.visibleLayerStep);
      button.disabled=busy || !editable.length || target<0 || target>=editable.length;
    }
    const index = editable.indexOf(picker.value);
    for (const button of editor.querySelectorAll('[data-layer-step]')) {
      const target = index + Number(button.dataset.layerStep);
      button.disabled = busy || index < 0 || target < 0 || target >= editable.length;
    }
    editor.querySelector('[data-layer-order]').textContent = index < 0 ? 'Pomocná vrstva stránky.'
      : `Pořadí ${index + 1} z ${editable.length} · od pozadí k popředí`;
    refreshCarousel();
    if (track) track.append(addLayer);
  }
  function refreshPicker(selected = picker.value) {
    const layers = order.map((key, i) => {
      const layer = {...state.layers.find(l => l.key === key), ...drafts.get(key)};
      return {...layer, position:i + 1, enabled:visibility.enabled(key, !layer.disabled)};
    }).sort((a, b) => Number(b.enabled) - Number(a.enabled));
    // Keep an explicit selection, including an inactive alternative. On first
    // load prefer a visible drawing; the numbers still describe paint order.
    if (!layers.some(layer => layer.key === selected)) {
      selected = (layers.find(layer => layer.enabled && layer.artwork)
        || layers.find(layer => layer.artwork) || layers[0])?.key;
    }
    const options = layers.map(layer => [layer.key,
      `${layer.position}. ${layer.group ? layer.group + ' / ' : ''}${layer.name}${layer.enabled ? '' : ' · vypnuto'}`]);
    setOptions(picker, options, selected);
    setOptions(brightnessPicker, options, selected);
  }
  function current() { return state.layers.find(l => l.key === picker.value); }
  function value() { const layer = current(); return {...layer, ...drafts.get(layer.key)}; }
  function setOptions(select, options, selected) {
    select.replaceChildren(...options.map(([value, label]) => new Option(label, value, false, value === selected)));
  }
  function images(layer, chosenStyle) {
    const options = layer.choices.filter(c => c.style === chosenStyle).map(c => [c.image, c.name]);
    setOptions(image, options, layer.image);
    image.disabled = !options.length || layer.description;
  }
  function showLayer() {
    form.hidden = !current();
    if (!current()) { controls(); return; }
    const layer = value();
    brightnessPicker.value = layer.key;
    visible.checked=visibility.enabled(layer.key,!layer.disabled); visible.disabled=visibility.saving || dirty() || !visibility.has(layer.key);
    // Compact display only; untouched coordinates keep their full XML precision.
    for (const key of Object.keys(fields)) fields[key].value = Number(layer[key].toFixed(key === 'scale' ? 4 : 2));
    fields.scale.disabled = !layer.uniform;
    const selected = layer.choices.find(c => c.image === layer.image);
    const styles = [...new Set(layer.choices.map(c => c.style))];
    setOptions(style, styles.map(s => [s, {'storyboard':'Storyboard','watercolor':'Watercolor','realistic':'Realistic','foglar':'Foglar'}[s] || s]), selected?.style);
    style.disabled = !styles.length || layer.description;
    images(layer, selected?.style || styles[0]);
    controls();
  }
  function change(updates, delay = 600) {
    const base = current();
    const updated = {...value(), ...updates};
    const delta = {key: base.key};
    for (const k of ['image', 'x', 'y', 'scale', 'rotation', 'brightness']) if (updated[k] !== base[k]) delta[k] = updated[k];
    if (Object.keys(delta).length > 1) drafts.set(base.key, delta); else drafts.delete(base.key);
    schedulePreview(delay);
  }
  function schedulePreview(delay = 600) {
    version++;
    clearTimeout(timer);
    refreshPicker(); controls();
    message(dirty() ? 'Neuložené změny · připravuji náhled…' : 'Beze změn.');
    if (!dirty() || delay === 0) preview();
    else timer = setTimeout(preview, delay);
  }
  async function request(method, suffix = '', attempt = 0, size = 1800) {
    const query = suffix === '/preview' ? '?crop=window&format=webp&max_size=' + size : '';
    const response = await fetch(url + suffix + query, {method, headers: {'Content-Type':'application/json'},
      body: JSON.stringify({revision:state.revision, changes:[...drafts.values()], order})});
    if (!response.ok) {
      const result = await response.json();
      // The initial page image and a draft can compete for the renderer lock.
      // Only retry read-only previews, never a save or image generation.
      if (suffix === '/preview' && result.error?.code === 'planning_busy' && attempt < 6) {
        await new Promise(resolve => setTimeout(resolve, Math.min(250 * 2 ** attempt, 2000)));
        return request(method, suffix, attempt + 1, size);
      }
      throw new Error(typeof result.error === 'string' ? result.error : result.error?.message || result.detail || 'Změnu se nepodařilo zpracovat.');
    }
    return response;
  }
  async function preview() {
    if (running || saving || !proof) return;
    const requested = version;
    running = true; previewError = ''; controls();
    let nextURL;
    try {
      const size = previewSize();
      if (dirty()) {
        const response = await request('POST', '/preview', 0, size);
        nextURL = URL.createObjectURL(await response.blob());
      } else {
        await visibility.load(!baselineLoaded);
        baselineLoaded=true;
        message(baselineMessage());
        return;
      }
      const source = nextURL;
      // Keep the previous proof until its replacement has fully loaded/decoded.
      const decoded = new Image(); decoded.src = source;
      await decoded.decode();
      if (version === requested) {
        const previousURL = objectURL;
        proof.setAttribute('href', source);
        objectURL = nextURL; nextURL = null;
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        if (previousURL) URL.revokeObjectURL(previousURL);
        message(dirty() ? 'Pracovní náhled · změny ještě nejsou uložené.' : 'Uložený stav · beze změn.');
      }
    } catch (error) {
      if (requested === version) {
        previewError = 'Náhled se neaktualizoval. ' + error.message;
        message(previewError, true);
      }
    }
    finally {
      if (nextURL) URL.revokeObjectURL(nextURL);
      running = false; controls();
      if (version !== requested) preview();
    }
  }
  picker.addEventListener('change', showLayer);
  for (const button of editor.querySelectorAll('[data-layer-step]')) {
    button.addEventListener('click', () => {
      moveLayer(picker.value,Number(button.dataset.layerStep));
    });
  }
  style.addEventListener('change', () => {
    const layer = value(); images(layer, style.value);
    if (image.value) change({image:image.value});
  });
  image.addEventListener('change', () => change({image:image.value}));
  visible.addEventListener('change', () => { visibility.set([picker.value],visible.checked).catch(error=>message(error.message,true)); controls(); });
  document.addEventListener('window-preview-visibility',()=>{ if(state) {
    refreshPicker(); controls(); if(current()) { visible.checked=visibility.enabled(picker.value,!current().disabled); visible.disabled=visibility.saving || dirty() || !visibility.has(picker.value); }
  } });
  document.addEventListener('window-visibility-saved',event=>{
    if (!state) return;
    state.revision=event.detail.page_revision;
    for (const pass of event.detail.passes) {
      const layer=state.layers.find(layer=>layer.key===pass.key);
      if (layer && pass.controlled) layer.disabled=!pass.enabled;
    }
    refreshPicker(); message('Viditelnost uložena.');
  });
  for (const [key, input] of Object.entries(fields)) input.addEventListener('input', () => {
    if (input.value !== '' && input.validity.valid) change({[key]:Number(input.value)});
  });
  reset.addEventListener('click', () => {
    drafts.clear(); order = state.layers.map(l => l.key); schedulePreview(0); showLayer();
  });
  retry?.addEventListener('click', preview);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (!dirty() || running || saving || !form.reportValidity()) return;
    clearTimeout(timer); saving = true; controls();
    message('Ukládám a kontroluji rozlišení…');
    try {
      const response = await request('PATCH');
      const result = await response.json();
      for (const layer of state.layers) Object.assign(layer, drafts.get(layer.key));
      state.layers = order.map(key => state.layers.find(l => l.key === key));
      state.revision = result.revision;
      document.dispatchEvent(new Event('window-render-saved'));
      baselineLoaded = false;
      drafts.clear(); version++; refreshPicker();
      message('Uloženo do XML.');
    } catch (error) { message(error.message + ' Při přerušeném spojení ověř stav obnovením stránky.', true); }
    finally { saving = false; showLayer(); controls(); if (!dirty()) preview(); }
  });
  let loading = false;
  async function loadLayers() {
    if ((!drawer.open && !carousel) || state || loading) return;
    loading = true;
    try {
      const response = await fetch(url);
      if (!response.ok) throw new Error('Vrstvy se nepodařilo načíst. Zkus otevřít Nástroje pro opakování.');
      state = await response.json();
      const emptyStyle=editor.closest('.window-reader').querySelector('[data-style-empty]');
      if(emptyStyle)emptyStyle.hidden=state.style_artwork_count!==0;
      order = state.layers.map(l => l.key);
      refreshPicker();
      showLayer(); message(editableOrder().length
        ? 'Viditelnost se ukládá automaticky. Pořadí, umístění a obrázek potvrď tlačítkem Uložit změny vrstev.'
        : 'Toto okno nemá obrázkové vrstvy v XML.');
      await preview();
    } catch (error) { message(error.message, true); }
    finally {
      loading = false;
      document.dispatchEvent(new CustomEvent('window-workspace-ready', {detail:'layers'}));
    }
  }
  drawer.addEventListener('toggle', loadLayers);
  loadLayers();
  document.addEventListener('window-render-opening', event => {
    if (dirty() || running || saving) {
      event.preventDefault(); message('Před změnou zdroje ulož nebo zruš rozpracované změny vrstev.', true);
      drawer.open = true;
    }
  });
  document.addEventListener('window-layers-lazura-saved', async () => {
    if (dirty() || running || saving) {
      document.dispatchEvent(new CustomEvent('window-layers-lazura-preview-ready',{detail:{ok:false}}));
      return;
    }
    state = null; baselineLoaded = false;
    await loadLayers();
    document.dispatchEvent(new CustomEvent('window-layers-lazura-preview-ready',{detail:{ok:!!state && !previewError}}));
  });
  window.addEventListener('beforeunload', event => { if (dirty()) { event.preventDefault(); event.returnValue = ''; } });
}

// Inspect a reference without modifying the finished composition.
// Fetch a larger image only on hover, keyboard focus or tap.
function referenceInspector(base, track, kind = 'Reference pro příští generování') {
  const pointer = desktopWindow;
  const panel = document.createElement('section'); panel.className = 'reference-preview'; panel.hidden = true;
  panel.setAttribute('role', 'region'); panel.setAttribute('aria-label', 'Detail podkladu');
  const header = document.createElement('header');
  const title = document.createElement('strong');
  const close = document.createElement('button'); close.type = 'button'; close.textContent = 'Zavřít ×';
  const zoom = document.createElement('button'); zoom.type = 'button'; zoom.textContent = '1:1';
  zoom.setAttribute('aria-label', 'Zobrazit skutečnou velikost obrázku'); zoom.setAttribute('aria-pressed', 'false');
  const actions = document.createElement('div'); actions.className = 'reference-preview-actions'; actions.append(zoom, close);
  const viewport = document.createElement('div'); viewport.className = 'reference-picture'; viewport.tabIndex = 0;
  viewport.setAttribute('aria-label', 'Zvětšený obrázek');
  const picture = document.createElement('img'); picture.alt = ''; picture.decoding = 'async';
  const source = document.createElement('p'); source.className = 'reference-source';
  const status = document.createElement('p'); status.setAttribute('role', 'status');
  viewport.append(picture); header.append(title, actions); panel.append(header, viewport, source, status); document.body.append(panel);
  let current, trigger, timer, vector, pinned = false, loading = false, failed = false;
  function hide() { clearTimeout(timer); panel.hidden = true; pinned = false; current = null; }
  function update() {
    if (!current) return;
    status.textContent = failed ? 'Detail se nepodařilo načíst. Zavři jej a otevři znovu.' : loading ? 'Načítám detail…'
      : `${kind} · ${pinned ? 'Zavři tlačítkem nebo Esc.' : 'Kliknutím na miniaturu náhled podržíš.'}`;
  }
  function show(ref, button, pin = false) {
    if ((!pointer.matches && !pin) || (pinned && !pin)) return;
    clearTimeout(timer); pinned = pin; trigger = button;
    if (current !== ref || failed) {
      current = ref; loading = true; failed = false; picture.style.visibility = 'hidden';
      title.textContent = ref.name; source.textContent = ref.image || '';
      picture.alt = ref.name;
      viewport.classList.remove('is-zoomed'); viewport.scrollTop = viewport.scrollLeft = 0;
      zoom.setAttribute('aria-pressed', 'false'); zoom.textContent = '1:1';
      vector?.remove(); vector = null; picture.hidden = !!ref.svg;
      if (ref.svg) {
        vector = ref.svg; viewport.append(vector); loading = false;
      } else {
        picture.src = ref.preview || base + '/layers/image?' + new URLSearchParams({key:ref.key, image:ref.image, format:'webp', max_size:1800});
      }
    }
    const bounds = track.getBoundingClientRect(), left = Math.max(12, bounds.right + 12);
    const beside = pointer.matches && !pin && getComputedStyle(track).display === 'grid'
      && innerWidth - left - 12 >= 300;
    panel.classList.toggle('reference-preview-beside', beside);
    panel.style.setProperty('--reference-preview-left', `${left}px`);
    const top = beside ? Math.max(12, bounds.top)
      : pointer.matches && !pin ? Math.max(12, Math.min(bounds.bottom + 8, innerHeight * .28)) : 12;
    panel.style.top = `${top}px`; panel.style.height = `${Math.max(200, innerHeight - top - 16)}px`;
    panel.hidden = false; update();
  }
  function leave() { if (!pinned) { clearTimeout(timer); timer = setTimeout(hide, 180); } }
  picture.addEventListener('load', () => { loading = false; picture.style.visibility = 'visible'; update(); });
  picture.addEventListener('error', () => { loading = false; failed = true; update(); });
  zoom.addEventListener('click', () => {
    pinned = true;
    const enlarged = viewport.classList.toggle('is-zoomed');
    zoom.setAttribute('aria-pressed', String(enlarged)); zoom.textContent = enlarged ? 'Přizpůsobit' : '1:1'; update();
  });
  panel.addEventListener('pointerenter', () => clearTimeout(timer));
  panel.addEventListener('pointerleave', leave);
  panel.addEventListener('focusin', () => clearTimeout(timer));
  panel.addEventListener('focusout', event => { if (!panel.contains(event.relatedTarget)) leave(); });
  close.addEventListener('click', () => { const button = trigger; hide(); button?.focus({preventScroll:true}); hide(); });
  document.addEventListener('keydown', event => { if (event.key === 'Escape') hide(); });
  document.addEventListener('pointerdown', event => {
    if (!panel.contains(event.target) && !track.contains(event.target)) hide();
  });
  track.addEventListener('scroll', () => { if (!pinned) hide(); }); window.addEventListener('resize', hide);
  return {pointer, hide, update, bind(button, ref) {
    const value = () => typeof ref === 'function' ? ref() : ref;
    // Reflow beneath a stationary pointer must not open a preview after a toggle.
    button.addEventListener('pointermove', event => {
      if (event.pointerType !== 'mouse' || pinned) return;
      clearTimeout(timer); timer = setTimeout(() => show(value(), button), 250);
    });
    button.addEventListener('pointerleave', leave);
    button.addEventListener('focus', () => { if (button.matches(':focus-visible')) show(value(), button); });
    button.addEventListener('blur', event => { if (!panel.contains(event.relatedTarget)) leave(); });
    button.addEventListener('click', () => show(value(), button, true));
  }};
}

for (const stage of document.querySelectorAll('.window-stage')) {
  const button = stage.querySelector('[data-window-enlarge]'), proof = stage.querySelector('.sheet image');
  if (!button || !proof) continue;
  const inspector = referenceInspector('', stage, 'Aktuální náhled okna');
  inspector.bind(button, () => {
    const ref = {name: document.title.split(' · My Red Star')[0], preview: proof.getAttribute('href')};
    const lettering = stage.querySelector('[data-window-lettering]');
    if (lettering?.getAttribute('visibility') === 'visible') {
      const svg = stage.querySelector('.sheet svg').cloneNode(true);
      const box = svg.viewBox.baseVal;
      svg.setAttribute('width', box.width); svg.setAttribute('height', box.height);
      // Both SVGs share the DOM; keep clipping references local to the detail.
      for (const node of svg.querySelectorAll('[id]')) node.id = 'detail-' + node.id;
      for (const node of svg.querySelectorAll('[clip-path]')) {
        node.setAttribute('clip-path', node.getAttribute('clip-path').replace('url(#', 'url(#detail-'));
      }
      ref.svg = svg;
    }
    return ref;
  });
  const update = () => {
    button.disabled = !proof.getAttribute('href') || stage.getAttribute('aria-busy') === 'true' || !stage.querySelector('.preview-progress').hidden;
  };
  const observer = new MutationObserver(update); observer.observe(stage, {attributes:true, subtree:true, attributeFilter:['href', 'aria-busy', 'hidden']});
  update();
}

// One explicit window lock, shared by Composition and Layers.
for (const controls of document.querySelectorAll('[data-artwork-protection]')) {
  const button=controls.querySelector('[data-protection-toggle]');
  const status=controls.querySelector('[data-protection-status]');
  const url=controls.dataset.artworkProtection;
  let value;
  async function request(method='GET',body) {
    const response=await fetch(url,{method,headers:{'Content-Type':'application/json'},
      ...(body?{body:JSON.stringify(body)}:{})});
    const result=await response.json();
    if (!response.ok) throw new Error(result.error?.message || result.detail || 'Ochranu se nepodařilo uložit.');
    return result;
  }
  function show() {
    status.textContent=value.protected?'Protected · kresba je chráněná':'';
    button.textContent=value.protected?'Odemknout kresbu':'Zapnout Protected';
    button.disabled=false;
  }
  request().then(result=>{value=result;show();}).catch(error=>{status.textContent=error.message;});
  button.addEventListener('click',async()=>{
    if (document.querySelector('[data-layer-save]:not(:disabled),[data-layer-draft-save]:not(:disabled),[data-transform-save]:not(:disabled)')) {
      status.textContent='Nejdřív ulož nebo zruš rozpracované změny.';return;
    }
    const desired=!value.protected;
    button.disabled=true;
    try {
      const fresh=await request();
      value=await request('PUT',{revision:fresh.revision,protected:desired});
      show();window.location.reload();
    } catch (error) {status.textContent=error.message;button.disabled=false;}
  });
}
