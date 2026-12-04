'use strict';
for (const panel of document.querySelectorAll('[data-layers-lazura-url]')) {
  const url = panel.dataset.layersLazuraUrl;
  const workspace=panel.closest('.window-reader');
  const stage=workspace.querySelector('.window-stage');
  const visibility=visibilityPreview(workspace,url.replace(/\/composition\/components$/,''),'layers');
  const washes=lazuraCarousel(workspace,url.replace(/\/composition\/components$/,''));
  const washType=lazuraTypePicker(panel,url,load);
  const roles = ['lazura-ai','lazura-python'];
  const applyButtons=new Map();
  const otherCards=new Map();
  for (const role of roles) {
    const card=workspace.querySelector(`[data-lazura-card="${role}"]`);
    const button=document.createElement('button'); button.type='button'; button.textContent='Přidat do XML'; button.hidden=true;
    button.addEventListener('click',async()=>{
      const ready=proposal(role); if (!ready || button.disabled) return;
      busy=true; controls(); lazuraProgress(stage,'Přidávám lazuru do XML…');
      try { state=await write('PATCH',{job:ready.id,enabled:true},role); await changed(); await refresh(); }
      catch(error) { message(error.message,true); lazuraProgress(stage,error.message,true); }
      finally { busy=false; controls(); }
    });
    card.append(button); applyButtons.set(role,button);
  }
  const generate = panel.querySelector('[data-layers-lazura-generate]');
  const toggles = {
    'lazura-ai':workspace.querySelector('[data-layers-lazura-visible]'),
    'lazura-python':workspace.querySelector('[data-layers-lazura-python-visible]')
  };
  const status = panel.querySelector('[data-layers-lazura-status]');
  const showResult=document.createElement('button'); showResult.type='button';
  showResult.className='lazura-result-link'; showResult.textContent='Ukázat výsledek'; showResult.hidden=true;
  panel.append(showResult);
  let resultKey;
  showResult.addEventListener('click',()=>{
    const card=[...workspace.querySelectorAll('.layer-track > [data-layer-key]')].find(card=>!card.hidden && card.dataset.layerKey===resultKey);
    if (!card) return;
    card.scrollIntoView({block:'nearest',inline:'center'});
    card.querySelector('[data-lazura-preview]')?.focus({preventScroll:true});
  });
  let state, busy=false, reconnecting=false, leaving=false, timer;
  let layerDrafts=workspace.dataset.layerDrafts==='true',layerBusy=workspace.dataset.layerPreviewBusy==='true';
  const roleOf = job => job.component || (job.style==='lazura-python' ? 'lazura-python' : 'lazura-ai');
  const component = role => role==='lazura-ai' ? state?.lazura : state?.python;
  function proposal(role) {
    const ready=state?.jobs.filter(job=>roleOf(job)===role && job.status==='ready' && job.source_matches).at(-1);
    return ready && !ready.selected ? ready : null;
  }
  async function read(response) {
    let result;
    try { result=await response.json(); }
    catch {
      const error=new Error('Server nevrátil úplnou odpověď. Ověřuji uložený stav.');
      error.reconnect=true; throw error;
    }
    if (!response.ok) {
      const error=new Error(result.error?.message || result.error || result.detail || 'Operace selhala ('+response.status+').');
      error.reconnect=response.status>=500; throw error;
    }
    return result;
  }
  function message(text,error=false,keep=false) {
    const stale=[state?.lazura,state?.python].some(value=>value?.available && value.reason);
    if (!error && !keep && stale && !state?.busy)
      text='Lazury vznikly ze staršího podkladu. Zapnutím uložíš jejich použití nad současným podkladem.';
    status.textContent=text; status.classList.toggle('error',error);
    status.hidden=!error && !keep && !state?.busy && !reconnecting && !stale;
  }
  function controls() {
    const locked=visibility.saving || busy || leaving || reconnecting || state?.busy || layerDrafts || layerBusy;
    washType.lock(locked);
    panel.setAttribute('aria-busy',String(!!(busy || state?.busy)));
    generate.disabled=locked || !state?.source_available;
    generate.title=state?.source_reason || '';
    generate.textContent=state?.busy
      ? state.jobs.find(job=>job.status==='running')?.stage==='python' ? 'Lazura · vyhlazuji…' : 'Lazura · generuje se…'
      : 'Vytvořit lazuru';
    const latest=state?.latest_job;
    resultKey=latest?.status==='ready'
      ? [state.lazura,state.python,...(state.other_washes || [])].find(value=>value?.job===latest.id)?.keys?.[0] : null;
    showResult.hidden=!resultKey; showResult.disabled=locked;
    for (const role of roles) {
      const toggle=toggles[role], value=component(role), ready=proposal(role);
      if (!toggle) continue;
      const enabled=(value?.keys || []).some(key=>visibility.enabled(key));
      toggle.checked=!ready && enabled;
      toggle.indeterminate=false;
      toggle.disabled=visibility.saving || busy || leaving || layerDrafts || !!ready || !visibility.ready || !(value?.keys || []).some(key=>visibility.has(key));
      toggle.closest('label').title=layerDrafts ? 'Nejdřív ulož nebo zruš změny vrstev.'
        : ready ? 'Nový návrh nejdřív přidej tlačítkem Přidat do XML.' : value?.reason
          ? 'Starší podklad. Zapnutí uloží použití nad současným podkladem.' : 'Viditelnost se ukládá automaticky.';
      washes.update(role,value ? {...value,enabled} : value,ready,state?.jobs || [],!!state?.busy,layerDrafts,state?.wash_type || washType.value);
      const apply=applyButtons.get(role); apply.hidden=!ready; apply.disabled=locked;
    }
    const otherSlots=new Set((state?.other_washes || []).map(value=>value.wash_type+':'+value.role));
    for (const [slot,item] of otherCards) if (!otherSlots.has(slot)) item.card.hidden=true;
    for (const value of state?.other_washes || []) {
      const slot=value.wash_type+':'+value.role;
      let item=otherCards.get(slot);
      if (!item) {
        // Same pigment inspector and visibility control as the selected type,
        // without its generation/proposal actions or duplicate selector IDs.
        const card=workspace.querySelector(`[data-lazura-card="${value.role}"]`).cloneNode(true);
        card.dataset.lazuraCard=slot;
        for (const button of card.querySelectorAll('button:not([data-lazura-preview])')) button.remove();
        const toggle=card.querySelector('input');
        toggle.removeAttribute('data-layers-lazura-visible');
        toggle.removeAttribute('data-layers-lazura-python-visible');
        item={card,toggle,value}; otherCards.set(slot,item);
        toggle.addEventListener('change',()=>{
          visibility.set(item.value.keys,toggle.checked).catch(error=>message(error.message,true));
          controls();
        });
        workspace.querySelector('.layer-track').append(card);
        washes.register(card,slot);
      }
      item.value=value;
      const enabled=value.keys.some(key=>visibility.enabled(key));
      item.toggle.checked=enabled; item.toggle.indeterminate=false;
      item.toggle.disabled=visibility.saving || busy || leaving || layerDrafts || !visibility.ready || !value.keys.some(key=>visibility.has(key));
      item.toggle.closest('label').title=layerDrafts ? 'Nejdřív ulož nebo zruš změny vrstev.' : 'Viditelnost se ukládá automaticky.';
      washes.update(value.role,{...value,enabled},null,[],false,layerDrafts,value.wash_type,slot);
    }
    document.dispatchEvent(new CustomEvent('window-lazura-cards-updated',{detail:{workspace}}));
  }
  async function write(method,fields,role='lazura-ai') {
    return read(await fetch(url,{method,headers:{'Content-Type':'application/json'},
      body:JSON.stringify({revision:state.revision,sourceMode:'layers',component:role,washType:washType.value,...fields})}));
  }
  function changed() {
    return new Promise((resolve,reject)=>{
      const finish=event=>{
        clearTimeout(timeout); document.removeEventListener('window-layers-lazura-preview-ready',finish);
        if (event.detail?.ok) resolve(); else reject(new Error('Viditelnost je uložená, náhled se nepodařilo načíst. Obnov stránku.'));
      };
      const timeout=setTimeout(()=>{
        document.removeEventListener('window-layers-lazura-preview-ready',finish);
        reject(new Error('Viditelnost je uložená, načítání náhledu trvá příliš dlouho. Obnov stránku.'));
      },25000);
      document.addEventListener('window-layers-lazura-preview-ready',finish);
      document.dispatchEvent(new Event('window-layers-lazura-saved'));
      document.dispatchEvent(new Event('window-render-saved'));
    });
  }
  async function refresh() {
    const previous=state?.revision;
    state=await read(await fetch(url+'?'+new URLSearchParams({source_mode:'layers',wash_type:washType.value}))); reconnecting=false;
    if (previous && previous!==state.revision && !layerDrafts && !layerBusy) await changed();
    const latest=state.jobs.at(-1);
    message(state.source_reason || (state.busy
      ? 'Společná lazura se generuje na serveru. Můžeš odejít a vrátit se.'
      : proposal('lazura-python') || proposal('lazura-ai') ? 'PNG lazury je uložený; automatické přidání do XML nebylo dokončeno.'
      : state.lazura.reason || (state.lazura.available
        ? 'Viditelnost lazur se ukládá automaticky.'
        : '')));
    if (latest && ['failed','interrupted'].includes(latest.status)) message(latest.error,true);
    const failedPython=state.jobs.filter(job=>job.python_error).at(-1);
    if (failedPython && failedPython===state.jobs.filter(job=>roleOf(job)==='lazura-ai').at(-1))
      message(failedPython.python_error,true);
    if (latest?.integration_error) message(latest.integration_error,true);
    if (latest?.status==='ready' && !latest.source_matches && !roles.some(role=>proposal(role)))
      message('Skladba Layers se změnila. PNG je uložený ve složce lazur; pro aktuální vrstvy vytvoř novou lazuru.');
    // Completion belongs to the job's type, even if the picker now selects
    // another type. A stopped worker is not necessarily a successful result.
    const finished=state.latest_job;
    if (finished && !state.busy) {
      const label=(finished.wash_type==='splattered' ? 'Rozprskaná' : 'Jemná')+' · '+(finished.style==='lazura-python' ? 'Python' : 'OpenAI');
      if (['failed','interrupted'].includes(finished.status)) message(label+': '+finished.error,true);
      else if (finished.status==='ready' && !finished.integration_error && !finished.python_error)
        message(label+' je hotová. Náhled a checkbox najdeš v seznamu vrstev.',false,true);
    }
  }
  function schedule() {
    clearTimeout(timer);
    if (!leaving && (state?.busy || reconnecting)) timer=setTimeout(load,4000);
  }
  async function load() {
    if (busy || leaving) return;
    busy=true; controls();
    try { await refresh(); }
    catch (error) { reconnecting=error instanceof TypeError || error.reconnect; message(error.message,true); }
    finally {
      busy=false; controls(); schedule();
      document.dispatchEvent(new CustomEvent('window-workspace-ready',{detail:'lazura'}));
    }
  }
  generate.addEventListener('click',async()=>{
      if (generate.disabled) return;
      const check=new Event('window-render-opening',{cancelable:true}); document.dispatchEvent(check);
      if (check.defaultPrevented) { message('Nejdřív ulož nebo zruš rozpracované změny vrstev.',true); return; }
      busy=true; controls();
      message('Generuji lazuru OpenAI ze společných vrstev, potom naváže vyhlazení Python…');
      try { await write('POST',{}); await refresh(); }
      catch (error) {
        reconnecting=error instanceof TypeError || error.reconnect;
        message(reconnecting ? 'Spojení se přerušilo. Ověřuji stav na serveru; generování znovu nespouštím.' : error.message,true);
      } finally { busy=false; controls(); schedule(); }
    });
  for (const role of roles) {
    toggles[role]?.addEventListener('change',()=>{
      visibility.set(component(role)?.keys || [],toggles[role].checked).catch(error=>message(error.message,true));
      controls();
    });
  }
  document.addEventListener('window-preview-visibility',controls);
  document.addEventListener('window-visibility-saved',event=>{
    if (state) state.revision=event.detail.page_revision;
    load();
  });

  document.addEventListener('window-render-saved',()=>{if(!busy)load();});
  document.addEventListener('window-layer-draft-state',event=>{
    layerDrafts=event.detail.dirty;layerBusy=event.detail.busy;controls();
  });
  document.addEventListener('window-render-opening',event=>{if(busy)event.preventDefault();});
  document.addEventListener('window-source-leaving',()=>{leaving=true;clearTimeout(timer);controls();});
  document.addEventListener('window-source-resume',()=>{leaving=false;load();});
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)load();});
  window.addEventListener('pagehide',()=>clearTimeout(timer));
  load();
}
