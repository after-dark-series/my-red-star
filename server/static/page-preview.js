'use strict';
// Full-page proofs may briefly compete with an XML save. Retry only this GET.
for (const stage of document.querySelectorAll('[data-page-preview-url]')) {
  const proofs = [...stage.querySelectorAll('[data-page-image]')];
  const progress = stage.querySelector('.preview-progress');
  const message = progress.querySelector('[data-preview-message]');
  const retry = progress.querySelector('[data-preview-retry]');
  let busy=false, stopped=false, controller;
  const objectURLs=new Map();
  async function loadProof(proof) {
    let next;
    try {
      let response;
      for (let attempt=0; ;attempt++) {
        try {
          response=await fetch(proof.dataset.previewUrl || stage.dataset.pagePreviewUrl,{signal:controller.signal});
          if (response.ok) break;
          const result=await response.json().catch(()=>null);
          const error=new Error(result?.error?.message || result?.detail || `Náhled se nepodařilo načíst (${response.status}).`);
          error.retryable=(response.status===409 && result?.error?.code==='planning_busy') || response.status>=500;
          throw error;
        } catch(error) {
          if (attempt>=5 || stopped || controller.signal.aborted || !(error.retryable || error instanceof TypeError)) throw error;
          message.textContent='Čekám na server a znovu načítám náhled…';
          await new Promise(resolve=>setTimeout(resolve,Math.min(250*2**attempt,2000)));
        }
      }
      next=URL.createObjectURL(await response.blob());
      const decoded=new Image(); decoded.src=next; await decoded.decode();
      if (stopped) return;
      proof.setAttribute('href',next);
      if (objectURLs.has(proof)) URL.revokeObjectURL(objectURLs.get(proof));
      objectURLs.set(proof,next); next=null;
    } finally {
      if (next) URL.revokeObjectURL(next);
    }
  }
  async function load() {
    if (busy) return;
    busy=true; stopped=false; progress.hidden=false; retry.hidden=true;
    progress.classList.remove('preview-error');
    message.textContent=proofs.length>1 ? 'Načítám dvojstranu…' : 'Načítám stránku…';
    controller=new AbortController();
    const timeout=setTimeout(()=>controller.abort(),25000);
    try {
      const results=await Promise.allSettled(proofs.map(loadProof));
      const failure=results.find(result=>result.status==='rejected');
      if (failure) throw failure.reason;
      progress.hidden=true;
    } catch(error) {
      if (!stopped) {
        progress.classList.add('preview-error'); retry.hidden=false;
        message.textContent=error.name==='AbortError' ? 'Server neodpověděl včas. Zkus načíst náhled znovu.' : error.message;
      }
    } finally {
      clearTimeout(timeout); busy=false;
    }
  }
  retry.addEventListener('click',load);
  window.addEventListener('pagehide',()=>{stopped=true;controller?.abort();});
  window.addEventListener('pageshow',event=>{if(event.persisted)load();});
  load();
}
