'use strict';
// Two explicit drawing inputs and one AI → Python wash workflow. All preview
// placement, blending, visibility and persistence belong to the shared renderer.
for (const panel of document.querySelectorAll('[data-components-url]')) {
  const url = panel.dataset.componentsUrl;
  const workspace = panel.closest('[data-composition-workspace]');
  const base = workspace.dataset.compositionWorkspace;
  const visibility=visibilityPreview(workspace,base,'composition');
  let previewRevision,referenceCount=0;
  const track = workspace.querySelector('.layer-track');
  const referenceStatus = workspace.querySelector('.carousel-status');
  const stage = workspace.querySelector('.window-stage');
  const proof = stage.querySelector('.sheet image');
  const empty = stage.querySelector('[data-composition-empty]');
  const progress = stage.querySelector('.preview-progress');
  const retry = stage.querySelector('[data-preview-retry]');
  const status = panel.querySelector('[data-component-status]');
  const buttons = [...panel.querySelectorAll('[data-component-generate]')];
  const toggles = [...workspace.querySelectorAll('[data-component-visible]')];
  const inspector = referenceInspector(base,track);
  const washes = lazuraCarousel(workspace,base);
  const washType=lazuraTypePicker(panel,url,poll);
  const decomposition=compositionDecomposition(workspace,base,value=>{busy=value;controls();});
  const washCards = [...track.querySelectorAll('[data-lazura-card]')];
  let state, busy=false, reconnecting=false, leaving=false, timer;
  const applyButtons=new Map();
  const labels = {foglar:'Foglar', 'lazura-ai':'Lazura · OpenAI', 'lazura-python':'Lazura · Python'};
  const drawingReview=compositionProposalReview(workspace,base,async proposal=>{
    busy=true; controls();
    try {
      state=await read(await fetch(url,{method:'PATCH',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({revision:proposal.revision,component:'foglar',job:proposal.job.id,enabled:true})}));
      await preview(); document.dispatchEvent(new Event('window-render-saved'));
    } finally { busy=false; controls(); }
  },async proposal=>{
    busy=true; controls();
    try {
      const current=await read(await fetch(base+'/composition?format=json&style=foglar'));
      if(current.revision!==proposal.revision)throw new Error('Stránka se změnila. Obnov detail před zahozením návrhu.');
      const item=current.variants.flatMap(group=>group.items).find(item=>item.image===proposal.job.image);
      if(!item?.layer_key || item.active)throw new Error('Tento návrh už není nepoužitou kompozicí. Obnov detail.');
      await read(await fetch(base+'/layers/image?'+new URLSearchParams({revision:proposal.revision,key:item.layer_key}),{method:'DELETE'}));
      await load(); await references(); await preview();
      document.dispatchEvent(new Event('window-render-saved'));
      message('Návrh byl zahozen.');
    } catch(error) { message(error.message,true); throw error; }
    finally { busy=false; controls(); }
  });
  for (const role of ['lazura-ai','lazura-python']) {
    const button=document.createElement('button'); button.type='button'; button.hidden=true;
    button.textContent='Přidat do XML';
    const target=workspace.querySelector(`[data-lazura-card="${role}"]`);
    target.append(button); applyButtons.set(role,button);
    button.addEventListener('click',async()=>{
      const latest=state?.jobs.filter(job=>job.component===role && job.status==='ready').at(-1);
      if (!latest || button.disabled) return;
      busy=true; controls(); lazuraProgress(stage,'Přidávám vrstvu do XML…');
      try {
        state=await read(await fetch(url,{method:'PATCH',headers:{'Content-Type':'application/json'},
          body:JSON.stringify({revision:state.revision,component:role,job:latest.id,enabled:true,washType:washType.value})}));
        await preview(); document.dispatchEvent(new Event('window-render-saved'));
      } catch(error) { message(error.message,true); lazuraProgress(stage,error.message,true); }
      finally { busy=false; controls(); }
    });
  }
  async function read(response) {
    const result = await response.json();
    if (!response.ok) throw new Error(typeof result.error === 'string' ? result.error : result.error?.message || result.detail || `Operace selhala (${response.status}).`);
    return result;
  }
  function component(role) { return state?.components.find(c=>c.role===role); }
  function drawingMessage() { return state?.drawing?.reason || (state?.drawing?.available
    ? `Kompozice z XML · ${state.drawing.label} · ${state.drawing.name}.`
    : 'Toto okno zatím nemá uloženou kompozici.'); }
  function running() { return state?.jobs.find(j=>j.status==='running'); }
  function pythonError() { return state?.jobs.filter(j=>j.component==='lazura-ai').at(-1)?.python_error; }
  function message(text,error=false) {
    const stale=state?.components.some(c=>c.role!=='foglar' && c.available && c.reason);
    if (!error && stale && !running())
      text='Lazury vznikly ze staršího podkladu. Zapnutím uložíš jejich použití nad současným podkladem.';
    status.textContent=text; status.classList.toggle('error',error);
    status.hidden=!error && !running() && !reconnecting && !state?.drawing?.reason && !stale;
  }
  let nativeDraft = false;
  document.addEventListener('composition-transform-state', event => { nativeDraft=event.detail.pending; controls(); });
  document.addEventListener('window-render-saved', () => { if (!busy && !nativeDraft) initialize(); });
  function controls() {
    const locked = nativeDraft || visibility.saving || busy || leaving || reconnecting || !!running() || !state;
    decomposition.update(state?.drawing,locked);
    washType.lock(locked);
    panel.setAttribute('aria-busy',String(busy));
    for (const button of buttons) {
      const role=button.dataset.componentGenerate;
      const direct=role==='foglar' && button.dataset.componentInput==='composition';
      button.disabled = locked || (role!=='foglar' && (!component('foglar')?.available || state?.drawing?.style!=='foglar'))
        || (direct && !state?.drawing?.available)
        || (role==='lazura-python' && !state?.python_source?.available);
      const active=running()?.component===role && (role!=='foglar' || (running().input_mode || 'references')===button.dataset.componentInput);
      button.textContent = active
        ? role==='lazura-ai' && running().stage==='python' ? 'Lazura · vyhlazuji…' : `${labels[role]} · generuje se…`
        : role==='foglar' ? direct ? 'Storyboard do Foglaru' : 'Foglar (z referencí)' : 'Vytvořit lazuru';
      if (role==='foglar') button.title=direct
        ? state?.drawing?.available ? `Přímý převod kompozice z XML: ${state.drawing.name}. Výsledkem je nový návrh.`
          : state?.drawing?.reason || 'Nejdřív vyber existující kompozici v XML.'
        : 'Sestaví novou scénu podle XML a referencí v karuzelu.';
    }
    for (const toggle of toggles) {
      const value=component(toggle.dataset.componentVisible);
      const enabled=(value?.keys || []).some(key=>visibility.enabled(key));
      const latest=state?.jobs.filter(job=>job.component===toggle.dataset.componentVisible && job.status==='ready').at(-1);
      const proposal=latest && !latest.selected;
      toggle.checked=!proposal && enabled;
      toggle.disabled=nativeDraft || visibility.saving || busy || leaving || !!proposal || !visibility.ready || !(value?.keys || []).some(key=>visibility.has(key));
      const label=workspace.querySelector(`[data-component-label="${toggle.dataset.componentVisible}"]`);
      label.textContent=value?.reason ? 'Starší podklad' : value?.available ? enabled ? 'Zapnuto' : 'Vypnuto' : 'Zatím není';
      toggle.closest('label').title=proposal ? 'Nový návrh nejdřív přidej do XML.' : value?.reason
        ? 'Starší podklad. Zapnutí uloží použití nad současným podkladem.' : 'Viditelnost se ukládá automaticky.';
    }
    for (const role of ['lazura-ai','lazura-python']) {
      const latest=state?.jobs.filter(job=>job.component===role && job.status==='ready').at(-1);
      const value=component(role);
      const shown=value ? {...value,enabled:(value.keys || []).some(key=>visibility.enabled(key))} : value;
      washes.update(role,shown,latest && !latest.selected ? latest : null,state?.jobs || [],!!running(),false,washType.value);
    }
    for (const [role,button] of applyButtons) {
      const latest=state?.jobs.filter(job=>job.component===role && job.status==='ready').at(-1);
      button.hidden=!latest || latest.selected; button.disabled=locked;
    }
    const proposedDrawing=state?.jobs.filter(job=>job.component==='foglar' && job.status==='ready').at(-1);
    drawingReview.update(proposedDrawing && !proposedDrawing.selected ? proposedDrawing : null,state?.revision,locked);
    referenceStatus.textContent=`${state?.drawing?.available ? 'Kompozice · '+state.drawing.label+' · '+state.drawing.name+' · ' : ''}Podklady pro Foglar: ${referenceCount}`;
    referenceStatus.hidden=true;
    for (const button of track.querySelectorAll('button')) if (!button.hasAttribute('data-lazura-preview')) button.disabled=locked;
  }
  function fit() { fitWindowCarousel(track,stage,proof); }
  new ResizeObserver(fit).observe(stage);
  async function references() {
    const refs=await read(await fetch(base+'/composition?format=json&style=foglar'));
    inspector.hide(); track.replaceChildren(drawingReview.card,...washCards);
    for (const ref of refs.references) {
      const card=document.createElement('div'); card.className='layer-card';
      const thumb=document.createElement('button'); thumb.type='button'; thumb.className='layer-thumbnail';
      thumb.setAttribute('aria-label',`Zvětšit referenci ${ref.name}`);
      const image=document.createElement('img'); image.alt=ref.name;
      lazyThumbnail(image,base+'/layers/image?'+new URLSearchParams({key:ref.key,image:ref.image,format:'webp'}),track);
      image.addEventListener('load',fit); thumb.append(image); inspector.bind(thumb,ref);
      const caption=document.createElement('div'); caption.className='reference-caption'; caption.textContent=ref.objects.join(', ') || ref.name;
      const remove=document.createElement('button'); remove.type='button'; remove.textContent='Odebrat referenci'; remove.className='reference-remove';
      remove.setAttribute('aria-label',`Odebrat referenci ${ref.name}`);
      remove.addEventListener('click',async()=>{
        if (busy || running()) return;
        busy=true; controls();
        try {
          await read(await fetch(base+'/composition/references?'+new URLSearchParams({key:ref.key,revision:state.revision}),{method:'DELETE'}));
          await load(); await references(); message('Reference odebrána. Hotové složky zůstávají zachované.');
        } catch(error) { message(error.message,true); }
        finally { busy=false; controls(); }
      });
      card.append(thumb,caption,remove); track.append(card);
    }
    const add = document.createElement('button'); add.type = 'button'; add.className = 'carousel-add'; add.textContent = '+ Přidat referenci';
    add.addEventListener('click', () => {
      if (busy || running()) return;
      objectLibraryPicker('Přidat referenci', async image => {
        busy=true; controls();
        try {
          await read(await fetch(base+'/composition/references', {method:'POST', headers:{'Content-Type':'application/json'},
            body:JSON.stringify({revision:state.revision,image})}));
          await load(); await references(); message('Reference přidána do XML.');
        } finally { busy=false; controls(); }
      });
    });
    track.append(add);
    referenceCount=refs.references.length; fit(); controls();
  }
  async function preview() {
    if (nativeDraft) return;
    stage.setAttribute('aria-busy','true'); progress.hidden=false; retry.hidden=true; empty.hidden=true;
    progress.querySelector('[data-preview-message]').textContent='Načítám vrstvy náhledu…';
    try {
      const version=JSON.stringify([state.revision,state.drawing?.image,state.drawing?.version]);
      await visibility.load(previewRevision!==version); previewRevision=version;
      progress.hidden=true; fit(); controls();
    } catch(error) {
      progress.classList.add('preview-error'); retry.hidden=false;
      progress.querySelector('[data-preview-message]').textContent=error.message;
    } finally { stage.setAttribute('aria-busy','false'); }
  }
  async function load() {
    state=await read(await fetch(url+'?'+new URLSearchParams({wash_type:washType.value})));
    reconnecting=false; controls();
  }
  function schedule() { clearTimeout(timer); if (!leaving && (running() || reconnecting)) timer=setTimeout(poll,4000); }
  async function poll() {
    if (leaving) return;
    if (busy || nativeDraft) { schedule(); return; }
    busy=true; controls();
    try {
      await load(); await preview();
      const latest=state.jobs.at(-1);
      message(running() ? `${labels[running().component]} se generuje na serveru. Můžeš odejít a vrátit se.`
        : latest && ['failed','interrupted'].includes(latest.status) ? latest.error
        : latest?.integration_error || pythonError() || drawingMessage());
    } catch(error) { reconnecting=error instanceof TypeError; message(error.message,true); }
    finally { busy=false; controls(); schedule(); }
  }
  for (const button of buttons) button.addEventListener('click',async()=>{
    if (button.disabled) return;
    const role=button.dataset.componentGenerate;
    const inputMode=button.dataset.componentInput;
    busy=true; controls(); message(role==='lazura-ai' ? 'Generuji lazuru OpenAI, potom naváže vyhlazení Python…'
      : inputMode==='composition' ? `Převádím ${state.drawing.name} přímo do Foglaru…` : 'Generuji Foglar z referencí…');
    try {
      await read(await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({revision:state.revision,component:role,sourceMode:'composition',
          ...(role==='foglar' ? {inputMode} : {washType:washType.value})})}));
      await load(); await preview();
      message(running() ? role==='lazura-ai' ? 'Lazury OpenAI a Python vznikají na serveru. Můžeš odejít a vrátit se.' : 'Foglar se generuje na serveru.'
        : role==='lazura-ai' ? 'Hotové lazury se automaticky přidaly do XML.' : 'Foglar je připravený. Otevři Prohlédnout návrh a zkontroluj výsledek.');
    } catch(error) { reconnecting=error instanceof TypeError; message(error.message,true); }
    finally { busy=false; controls(); schedule(); }
  });
  for (const toggle of toggles) toggle.addEventListener('change',()=>{
    visibility.set(component(toggle.dataset.componentVisible)?.keys || [],toggle.checked).catch(error=>message(error.message,true));
    controls();
  });
  document.addEventListener('window-preview-visibility',controls);
  document.addEventListener('window-visibility-saved',event=>{
    if (state) state.revision=event.detail.page_revision;
    load().catch(error=>message(error.message,true));
  });

  retry.addEventListener('click',preview);
  async function initialize() {
    busy=true; controls();
    try { await load(); await references(); await preview(); message(running() ? 'Generování běží na serveru.' : state.jobs.at(-1)?.integration_error || pythonError() || drawingMessage()); }
    catch(error) { reconnecting=error instanceof TypeError; message(error.message,true); }
    finally {
      busy=false; controls(); schedule();
      document.dispatchEvent(new CustomEvent('window-workspace-ready', {detail:'composition'}));
    }
  }
  document.addEventListener('window-render-opening', event => { if (busy) event.preventDefault(); });
  document.addEventListener('window-source-leaving', () => { leaving=true; clearTimeout(timer); controls(); });
  document.addEventListener('window-source-resume', () => { leaving=false; poll(); });
  document.addEventListener('visibilitychange',()=>{ if (!document.hidden && !busy) poll(); });
  window.addEventListener('pagehide',()=>clearTimeout(timer));
  initialize();
}

// A pending drawing can only be used from its own loaded, read-only review.
function compositionProposalReview(workspace,base,accept,discard) {
  const card=document.createElement('div');card.className='layer-card composition-proposal-card';card.hidden=true;
  const thumb=document.createElement('button');thumb.type='button';thumb.className='layer-thumbnail';thumb.setAttribute('aria-label','Zvětšit nový návrh Foglar');
  const thumbnail=document.createElement('img');thumbnail.alt='Nový návrh Foglar';thumb.append(thumbnail);
  thumbnail.addEventListener('load',()=>fitWindowCarousel(workspace.querySelector('.layer-track'),workspace.querySelector('.window-stage'),workspace.querySelector('.sheet image')));
  const caption=document.createElement('p');caption.className='reference-caption';caption.textContent='Nový návrh · Foglar';
  const inspect=document.createElement('button');inspect.type='button';inspect.textContent='Prohlédnout návrh';
  const discardCard=document.createElement('button');discardCard.type='button';discardCard.textContent='Zahodit návrh';
  discardCard.dataset.proposalDiscard='';
  card.append(thumb,caption,inspect,discardCard);
  const dialog=workspace.querySelector('[data-composition-review]');
  const image=dialog.querySelector('[data-review-image]');
  const name=dialog.querySelector('[data-review-name]');
  const status=dialog.querySelector('[data-review-status]');
  const save=dialog.querySelector('[data-review-apply]');
  const close=dialog.querySelector('[data-review-close]');
  const retry=dialog.querySelector('[data-review-retry]');
  const original=dialog.querySelector('[data-review-original]');
  const discardDialog=dialog.querySelector('[data-review-discard]');
  let pending,revision,locked=true,context,loading=false,submitting=false,ready=false,sequence=0,objectURL,controller;
  function message(value,error=false){status.textContent=value;status.classList.toggle('error',error);}
  function controls(){
    save.disabled=locked || loading || submitting || !ready;close.disabled=submitting;retry.disabled=loading || submitting;
    discardCard.disabled=locked || submitting || !pending;discardDialog.disabled=locked || submitting || !context;
    thumb.disabled=inspect.disabled=locked || submitting;
  }
  function release(){if(objectURL){URL.revokeObjectURL(objectURL);objectURL=null;}image.removeAttribute('src');}
  function dismiss(){if(submitting)return;sequence++;controller?.abort();context=null;ready=false;release();dialog.close();controls();}
  async function preview(){
    const current=++sequence;controller?.abort();controller=new AbortController();
    loading=true;ready=false;image.hidden=true;retry.hidden=true;release();controls();message('Načítám návrh v okně…');
    try {
      const response=await fetch(base+'/render-source/preview?'+new URLSearchParams({crop:'window',format:'webp',max_size:document.body.dataset.previewMax || 1200}),{
        method:'POST',headers:{'Content-Type':'application/json'},signal:controller.signal,
        body:JSON.stringify({revision:context.revision,mode:'composition',image:context.job.image})});
      if(!response.ok){
        const error=await response.json();throw new Error(error.error?.message || error.error || error.detail || 'Návrh se nepodařilo načíst.');
      }
      const bitmap=await response.blob();if(current!==sequence)return;
      objectURL=URL.createObjectURL(bitmap);image.src=objectURL;await image.decode();
      if(current!==sequence)return;
      ready=true;image.hidden=false;message('Náhled výsledku v okně. Použít zapíše tuto kompozici do XML.');
    } catch(error){if(current===sequence){retry.hidden=false;message(error.name==='EncodingError' ? 'Obrázek se nepodařilo zobrazit. Zkus načíst náhled znovu.' : error.message,true);}}
    finally{if(current===sequence){loading=false;controls();}}
  }
  function open(){
    if(locked || !pending)return;
    context={job:{...pending},revision};ready=false;
    name.textContent=pending.image.split('/').at(-1);
    original.href=base+'/composition?'+new URLSearchParams({style:'foglar',image:pending.image,format:'png',max_size:1800});
    dialog.showModal();preview();
  }
  thumb.addEventListener('click',open);inspect.addEventListener('click',open);retry.addEventListener('click',preview);
  close.addEventListener('click',dismiss);dialog.addEventListener('cancel',event=>{event.preventDefault();dismiss();});
  save.addEventListener('click',async()=>{
    if(save.disabled || !context)return;
    submitting=true;controls();message('Používám zobrazený návrh…');
    try{await accept(context);submitting=false;dismiss();}
    catch(error){message(error.message,true);}
    finally{submitting=false;controls();}
  });
  async function reject(proposal){
    if(locked || submitting || !proposal)return;
    submitting=true;controls();message('Zahazuji návrh…');
    try{await discard(proposal);submitting=false;dismiss();}
    catch(error){message(error.message,true);}
    finally{submitting=false;controls();}
  }
  discardCard.addEventListener('click',()=>reject(pending ? {job:{...pending},revision} : null));
  discardDialog.addEventListener('click',()=>reject(context));
  return {card,update(job,pageRevision,busy){
    if(job && (job.id!==pending?.id || job.image!==pending?.image)){
      thumbnail.src=base+'/composition?'+new URLSearchParams({style:'foglar',image:job.image,format:'webp',max_size:480});
    }
    pending=job;revision=pageRevision;locked=busy;card.hidden=!job;thumb.disabled=inspect.disabled=locked;controls();
  }};
}

// Read the selected PNG's frozen inventory. Opening this dialog never generates.
function compositionDecomposition(workspace,base,setBusy) {
  const launch=workspace.querySelector('[data-decomposition-open]');
  const dialog=workspace.querySelector('[data-decomposition-dialog]');
  const close=dialog.querySelector('[data-decomposition-close]');
  const reload=dialog.querySelector('[data-decomposition-reload]');
  const run=dialog.querySelector('[data-decomposition-run]');
  const sourceLabel=dialog.querySelector('[data-decomposition-source]');
  const objects=dialog.querySelector('[data-decomposition-objects]');
  const status=dialog.querySelector('[data-decomposition-status]');
  const result=dialog.querySelector('[data-decomposition-result]');
  let drawing,source,inventory=[],locked=true,loading=false,submitting=false,sequence=0,controller;
  function message(text,error=false){status.textContent=text;status.classList.toggle('error',error);}
  function selected(){return [...objects.querySelectorAll('input:checked')].map(input=>input.value);}
  function controls(){
    launch.disabled=locked || !drawing?.available;
    launch.title=drawing?.available ? 'Rozložit '+drawing.name+' na samostatné objekty' : 'Nejdřív vyber uloženou kompozici.';
    close.disabled=submitting;reload.disabled=loading || submitting;
    run.disabled=locked || loading || submitting || !selected().length;
    objects.querySelectorAll('input').forEach(input=>{input.disabled=loading || submitting || inventory.find(item=>item.id===input.value)?.exists;});
    dialog.setAttribute('aria-busy',String(loading || submitting));
  }
  async function read(response){
    let value;
    try{value=await response.json();}catch{throw new Error('Server nevrátil výsledek rozkladu. Načti seznam znovu a zkontroluj vytvořené objekty.');}
    if(!response.ok)throw new Error(value.error?.message || value.error || value.detail || 'Dekompozice se nepodařila.');
    return value;
  }
  function list(){
    objects.replaceChildren();
    for(const item of inventory){
      const row=document.createElement('div');row.className='decomposition-object';
      const label=document.createElement('label');
      const input=document.createElement('input');input.type='checkbox';input.value=item.id;
      input.checked=!item.exists;input.disabled=item.exists;input.addEventListener('change',controls);
      const title=document.createElement('span');title.textContent=item.id;label.append(input,title);row.append(label);
      if(item.exists){
        const link=document.createElement('a');link.textContent='Prohlédnout v Objects ↗';
        link.href='/'+document.body.dataset.profile+'/objects?'+new URLSearchParams({image:item.image});
        link.target='_blank';link.rel='noopener';row.append(link);
      }
      objects.append(row);
    }
    result.hidden=!inventory.some(item=>item.exists);controls();
  }
  async function load(){
    const request=++sequence;controller?.abort();controller=new AbortController();
    loading=true;inventory=[];result.hidden=true;objects.replaceChildren();controls();message('Načítám objekty kompozice…');
    try{
      const data=await read(await fetch(base+'/decomposition?'+new URLSearchParams({image:source}),{signal:controller.signal}));
      if(request!==sequence)return;
      // Keep the exact composition captured when the dialog was opened.
      if(data.image!==source)throw new Error('Seznam patří k jiné kompozici. Zavři dialog a otevři ho znovu.');
      inventory=data.objects;list();
      message(inventory.some(item=>!item.exists) ? 'Vzniknou samostatné PNG přes OpenAI. Existující objekty se nepřepisují.' : 'Všechny objekty už jsou v knihovně.');
    }catch(error){if(request===sequence && error.name!=='AbortError')message(error.message,true);}
    finally{if(request===sequence){loading=false;controls();}}
  }
  function dismiss(){if(submitting)return;sequence++;controller?.abort();loading=false;dialog.close();controls();}
  launch.addEventListener('click',()=>{
    if(launch.disabled)return;
    source=drawing.image;sourceLabel.textContent=drawing.name;
    dialog.showModal();load();
  });
  close.addEventListener('click',dismiss);reload.addEventListener('click',load);
  dialog.addEventListener('cancel',event=>{event.preventDefault();dismiss();});
  run.addEventListener('click',async()=>{
    if(run.disabled)return;
    const ids=selected();submitting=true;setBusy(true);controls();message('Rozkládám vybrané objekty…');
    try{
      const data=await read(await fetch(base+'/decomposition',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({image:source,objects:ids})}));
      const outputs=new Map((data.objects || []).map(item=>[item.id,item.image]));
      inventory=inventory.map(item=>outputs.has(item.id) ? {...item,image:outputs.get(item.id),exists:true} : item);
      list();message('Hotovo. Objekty jsou uložené v knihovně a připravené k prohlédnutí.');
    }catch(error){
      // Never automatically repeat a paid POST after a lost response.
      inventory=[];objects.replaceChildren();result.hidden=true;
      message(error.message+' Načti seznam znovu před dalším pokusem.',true);
    }finally{submitting=false;setBusy(false);controls();}
  });
  return {update(current,busy){drawing=current;locked=busy;controls();}};
}
