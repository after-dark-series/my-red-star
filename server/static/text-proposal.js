'use strict';
// Send only live instructions and the page revision, never scene/history XML.
for (const dialog of document.querySelectorAll('[data-proposal-url]')) {
  const workspace=dialog.closest('.window-reader');
  const open=workspace.querySelector('[data-proposal-open]');
  const form=dialog.querySelector('[data-proposal-form]');
  const text=dialog.querySelector('[data-proposal-text]');
  const save=dialog.querySelector('[data-proposal-save]');
  const status=dialog.querySelector('[data-proposal-status]');
  const reload=dialog.querySelector('[data-proposal-reload]');
  const exits=[...dialog.querySelectorAll('[data-proposal-close],[data-proposal-cancel]')];
  let state, original='', busy=false, conflicted=false;
  function dirty(){return !!state && text.value!==original;}
  function edited(){controls();if(!conflicted)message(dirty() ? 'Neuložené změny.' : '');}
  function message(value,error=false){status.textContent=value;status.classList.toggle('error',error);}
  function controls(){
    const pending=workspace.dataset.layerDrafts==='true' || workspace.dataset.layerPreviewBusy==='true';
    open.disabled=busy || pending;
    open.title=pending ? 'Nejdřív ulož nebo zruš změny vrstev.' : '';
    text.disabled=busy || !state;
    save.disabled=busy || conflicted || !dirty() || !text.value.trim();
    reload.disabled=busy;
    for(const button of exits)button.disabled=busy;
    dialog.setAttribute('aria-busy',String(busy));
  }
  async function read(response){
    const data=await response.json();
    if(!response.ok){
      if(response.status===409){conflicted=true;reload.hidden=false;}
      throw new Error(data.error?.message || data.error || data.detail || 'Návrh se nepodařilo uložit.');
    }
    return data;
  }
  async function load(){
    busy=true;state=null;controls();message('Načítám aktuální návrh…');
    try{
      const next=await read(await fetch(dialog.dataset.proposalUrl));
      original=next.text;
      state=next;text.value=original;
      conflicted=false;reload.hidden=true;message('Návrh je uložený. Po úpravě ho můžeš uložit.');
    }catch(error){reload.hidden=false;message(error.message,true);}
    finally{busy=false;controls();if(state)text.focus();}
  }
  open.addEventListener('click',()=>{
    const check=new Event('window-render-opening',{cancelable:true});document.dispatchEvent(check);
    if(check.defaultPrevented)return;
    const tools=workspace.querySelector('.reader-details');if(tools)tools.open=false;
    dialog.showModal();load();
  });
  function close(){if(!busy){state=null;text.value='';dialog.close();controls();}}
  for(const button of exits)button.addEventListener('click',close);
  dialog.addEventListener('cancel',event=>{event.preventDefault();close();});
  reload.addEventListener('click',load);
  text.addEventListener('input',edited);
  form.addEventListener('submit',async event=>{
    event.preventDefault();
    if(save.disabled || !form.reportValidity())return;
    busy=true;controls();message('Ukládám návrh…');
    try{
      const body={revision:state.revision,text:text.value.trim()};
      await read(await fetch(dialog.dataset.proposalUrl,{method:'PUT',headers:{'Content-Type':'application/json'},
        body:JSON.stringify(body)}));
      // Reload all read models together so layer/job revisions and the rendered
      // description match the just-saved canonical XML.
      state=null;original=text.value;window.location.reload();
    }catch(error){message(error.message,true);}
    finally{busy=false;controls();}
  });
  document.addEventListener('window-layer-draft-state',controls);
  window.addEventListener('beforeunload',event=>{if(dirty()){event.preventDefault();event.returnValue='';}});
  controls();
}
