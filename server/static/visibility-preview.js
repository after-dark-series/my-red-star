'use strict';
// Shared renderer supplies registered passes. Visibility autosaves independently
// of placement drafts, with optimistic screen compositing and conflict recovery.
const windowVisibilityPreviews=new WeakMap();
function visibilityPreview(workspace,base,mode) {
  if (windowVisibilityPreviews.has(workspace)) return windowVisibilityPreviews.get(workspace);
  const proof=workspace.querySelector('.window-stage .sheet image');
  const flags=new Map(), bitmaps=new Map(), composites=new Map();
  let state, ready=false, loading, sequence=0, saving=false, pending;
  const canvas=document.createElement('canvas'), context=canvas.getContext('2d');
  function notify() { document.dispatchEvent(new CustomEvent('window-preview-visibility',{detail:{mode}})); }
  function query(extra={}) { return new URLSearchParams({source_mode:mode,revision:state.revision,
    max_size:document.body.dataset.previewMax || 1200,...extra}); }
  async function read(response) {
    if (!response.ok) { const result=await response.json(); throw new Error(result.error?.message || result.error || result.detail); }
    return response;
  }
  async function bitmap(source) {
    const image=new Image(); image.src=source; await image.decode(); return image;
  }
  async function draw() {
    if (!ready) return;
    const version=++sequence;
    const stage=workspace.querySelector('.window-stage'), progress=stage.querySelector('.preview-progress');
    try {
      if (!state.local) {
        const signature=JSON.stringify(Object.fromEntries(flags));
        if (!composites.has(signature)) {
          stage.setAttribute('aria-busy','true'); progress.hidden=false;
          progress.querySelector('[data-preview-message]').textContent='Připravuji náhled efektů…';
          progress.querySelector('[data-preview-retry]').hidden=true;
          const response=await read(await fetch(base+'/preview-stack/image?'+query({visibility:signature})));
          const objectURL=URL.createObjectURL(await response.blob());
          await bitmap(objectURL); composites.set(signature,objectURL);
        }
        if (version===sequence) proof.setAttribute('href',composites.get(signature));
      } else {
        context.globalCompositeOperation='source-over'; context.fillStyle='#fff';
        context.fillRect(0,0,canvas.width,canvas.height);
        for (const pass of state.passes) {
          if (!pass.available || !(flags.get(pass.key) ?? pass.enabled)) continue;
          context.globalCompositeOperation=pass.blend==='multiply' ? 'multiply' : 'source-over';
          context.drawImage(bitmaps.get(pass.key),0,0,canvas.width,canvas.height);
        }
        proof.setAttribute('href',canvas.toDataURL('image/png'));
      }
      if (version===sequence) {
        stage.setAttribute('aria-busy','false'); progress.hidden=true;
      }
    } catch(error) {
      if (version===sequence) {
        stage.setAttribute('aria-busy','false'); progress.hidden=false; progress.classList.add('preview-error');
        progress.querySelector('[data-preview-message]').textContent=error.message;
        progress.querySelector('[data-preview-retry]').hidden=false;
      }
      throw error;
    }
  }
  const api={
    get ready() { return ready; },
    get saving() { return saving; },
    has(key) { return !!state?.passes.some(pass=>pass.key===key && pass.controlled && pass.available); },
    enabled(key,fallback=false) { return flags.get(key) ?? state?.passes.find(pass=>pass.key===key)?.enabled ?? fallback; },
    snapshot() {
      if (!ready) throw new Error('Počkej na načtení náhledu.');
      return {source_mode:mode,visibility:Object.fromEntries(flags),
        ...(mode==='layers' && workspace.dataset.windowStyle ? {style:workspace.dataset.windowStyle} : {})};
    },
    async load(force=false,recover=false) {
      if (saving && !recover) return pending;
      if (loading) return loading;
      if (ready && !force) { await draw(); return; }
      loading=(async()=>{
        ready=false;
        const response=await read(await fetch(base+'/preview-stack?'+new URLSearchParams({source_mode:mode})));
        const next=await response.json();
        if (state?.revision!==next.revision) {
          bitmaps.clear(); for (const value of composites.values()) URL.revokeObjectURL(value); composites.clear();
        }
        state=next;
        flags.clear();
        for (const pass of state.passes) if (pass.controlled) flags.set(pass.key,pass.enabled);
        if (state.local) {
          await Promise.all(state.passes.filter(pass=>pass.available && !bitmaps.has(pass.key)).map(async pass=>{
            const source=base+'/preview-stack/image?'+query({key:pass.key});
            bitmaps.set(pass.key,await bitmap(source));
          }));
          const first=bitmaps.values().next().value;
          canvas.width=first?.naturalWidth || state.width; canvas.height=first?.naturalHeight || state.height;
        }
        ready=true; await draw(); notify();
      })();
      try { await loading; } finally { loading=null; }
    },
    set(keys,enabled) {
      if (saving) return pending;
      const changes=Object.fromEntries(keys.filter(key=>api.has(key)).map(key=>[key,enabled]));
      if (!Object.keys(changes).length) return Promise.resolve();
      for (const [key,value] of Object.entries(changes)) flags.set(key,value);
      saving=true; notify();
      pending=(async()=>{
        try {
          await draw();
          notify();
          const response=await read(await fetch(base+'/visibility',{method:'PATCH',keepalive:true,
            headers:{'Content-Type':'application/json'},
            body:JSON.stringify({revision:state.revision,source_mode:mode,visibility:changes})}));
          const next=await response.json();
          const layout=passes=>JSON.stringify(passes.map(pass=>[pass.key,pass.blend,pass.controlled]));
          const changed=layout(state.passes)!==layout(next.passes);
          state=next; flags.clear();
          for (const pass of state.passes) if (pass.controlled) flags.set(pass.key,pass.enabled);
          for (const value of composites.values()) URL.revokeObjectURL(value); composites.clear();
          // The first wash may switch the drawing to multiply, splitting a
          // fixed pass. Fetch those new registered passes before compositing.
          if (changed) { bitmaps.clear(); await api.load(true,true); state.page_revision=next.page_revision; }
          else await draw();
          document.dispatchEvent(new CustomEvent('window-visibility-saved',{detail:state}));
        } catch(error) {
          // A lost response may have saved successfully. Always reread canon;
          // never retry a write or retain an optimistic unsaved checkbox.
          try { await api.load(true,true); } catch { ready=false; }
          throw error;
        } finally { saving=false; notify(); }
      })();
      return pending;
    },
    draw
  };
  // A quick return to the page must wait for the checkbox write to finish.
  document.addEventListener('click',event=>{
    const link=event.target.closest?.('a[href]');
    if (!saving || !link || event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || link.target==='_blank') return;
    event.preventDefault(); event.stopImmediatePropagation();
    pending.then(()=>link.click()).catch(()=>{});
  },true);
  document.addEventListener('window-render-opening',event=>{if(saving)event.preventDefault();});
  windowVisibilityPreviews.set(workspace,api); return api;
}
