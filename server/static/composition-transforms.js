'use strict';
for (const tools of document.querySelectorAll('[data-composition-transforms]')) {
  const url=tools.dataset.compositionTransforms;
  const workspace=tools.closest('.window-reader');
  const panel=tools.querySelector('[data-transform-panel]');
  const open=tools.querySelector('[data-transform-open]');
  const form=panel.querySelector('form'), picker=panel.querySelector('[data-transform-picker]');
  const status=panel.querySelector('[data-transform-status]');
  const save=panel.querySelector('[data-transform-save]'), reset=panel.querySelector('[data-transform-reset]');
  const proof=workspace.querySelector('.sheet image');
  const fields=Object.fromEntries([...panel.querySelectorAll('[data-transform-field]')].map(n=>[n.dataset.transformField,n]));
  workspace.append(panel);
  let state, drafts=new Map(), timer, version=0, busy=false, previewing=false, objectURL, savedURL;
  function message(text,error=false) { status.textContent=text; status.classList.toggle('error',error); }
  function controls() {
    save.disabled=!drafts.size || busy || previewing;reset.disabled=!drafts.size || busy;
    for (const input of [picker,...Object.values(fields)]) input.disabled=busy;
    if (state) fields.scale.disabled=busy || !state.layers.find(n=>n.key===picker.value)?.uniform;
    open.textContent=drafts.size ? 'Vložené vrstvy · neuložené změny' : 'Otočení a měřítko vložených vrstev';
    document.dispatchEvent(new CustomEvent('composition-transform-state',{detail:{pending:!!drafts.size || busy || previewing}}));
  }
  async function read(response) {
    if (response.ok) return response;
    const result=await response.json();throw new Error(typeof result.error==='string' ? result.error : result.error?.message || result.detail || 'Úpravu se nepodařilo zpracovat.');
  }
  function show() {
    const layer=state?.layers.find(n=>n.key===picker.value);form.hidden=!layer;
    if (layer) for (const [field,input] of Object.entries(fields)) input.value=Number((drafts.get(layer.key)?.[field] ?? layer[field]).toFixed(field==='scale' ? 6 : 2));
    controls();
  }
  async function load() {
    state=await (await read(await fetch(url))).json();
    const chosen=picker.value;
    picker.replaceChildren(...state.layers.map(n=>new Option(n.name,n.key)));
    if (state.layers.some(n=>n.key===chosen)) picker.value=chosen;
    message(state.layers.length ? 'Vyber vrstvu. Náhled se mění průběžně; změny se uloží až tlačítkem.' : 'Kompozice nemá uložené samostatné vrstvy. Přidej je v Layers.');show();
  }
  open.addEventListener('click',async()=>{
    workspace.querySelector('.reader-details').open=false;
    if (!panel.matches(':popover-open')) panel.showPopover();
    try { if (!drafts.size) {savedURL=proof.getAttribute('href');await load();} }
    catch(error) {message(error.message,true);}
  });
  panel.querySelector('[data-transform-close]').addEventListener('click',()=>panel.hidePopover());
  picker.addEventListener('change',show);
  async function paint(source) {
    const image=new Image();image.src=source;await image.decode();proof.setAttribute('href',source);
  }
  async function preview() {
    if (previewing || busy) return;
    const requested=version;previewing=true;controls();let next;
    try {
      if (!drafts.size) {await paint(savedURL);return;}
      const response=await read(await fetch(url+'/preview',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({revision:state.revision,changes:[...drafts.values()]})}));
      next=URL.createObjectURL(await response.blob());const image=new Image();image.src=next;await image.decode();
      if (requested===version) {
        proof.setAttribute('href',next);if(objectURL)URL.revokeObjectURL(objectURL);objectURL=next;next=null;
        message('Pracovní náhled · změny ještě nejsou uložené.');
      }
    } catch(error) {if(requested===version)message(error.message,true);}
    finally {if(next)URL.revokeObjectURL(next);previewing=false;controls();if(requested!==version)preview();}
  }
  for (const [field,input] of Object.entries(fields)) input.addEventListener('input',()=>{
    if (input.value==='' || !input.validity.valid || busy) return;
    const layer=state.layers.find(n=>n.key===picker.value), change={...drafts.get(layer.key),key:layer.key,[field]:Number(input.value)};
    for (const key of Object.keys(fields)) if(change[key]===layer[key])delete change[key];
    if(Object.keys(change).length>1)drafts.set(layer.key,change);else drafts.delete(layer.key);
    version++;clearTimeout(timer);controls();timer=setTimeout(preview,250);
  });
  reset.addEventListener('click',async()=>{
    drafts.clear();version++;clearTimeout(timer);show();
    try {await paint(savedURL);await load();}catch(error){message(error.message,true);}
  });
  form.addEventListener('submit',async event=>{
    event.preventDefault();if(!drafts.size || busy || previewing || !form.reportValidity())return;
    busy=true;clearTimeout(timer);controls();message('Ukládám a kontroluji rozlišení původních vrstev…');
    try {
      await read(await fetch(url,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({revision:state.revision,changes:[...drafts.values()]})}));
      drafts.clear();version++;await load();message('Uloženo. Původní vrstvy zůstávají samostatně upravitelné.');
      busy=false;controls();document.dispatchEvent(new Event('window-render-saved'));
      savedURL=url.replace('/transforms','/components/preview')+'?view=composite&max_size=1200&format=png';
      await paint(savedURL);
    }catch(error){message(error.message,true);}
    finally{busy=false;controls();}
  });
  document.addEventListener('window-render-opening',event=>{
    if(drafts.size || busy){event.preventDefault();message('Nejdřív ulož nebo zruš změny vložených vrstev.',true);}
  });
  window.addEventListener('beforeunload',event=>{if(drafts.size){event.preventDefault();event.returnValue='';}});
}
