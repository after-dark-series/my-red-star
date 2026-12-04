'use strict';
for (const workspace of document.querySelectorAll('[data-objects-workspace]')) {
  const folders=workspace.querySelector('[data-objects-folders]');
  const grid=workspace.querySelector('[data-objects-grid]');
  const status=workspace.querySelector('[data-objects-status]');
  const detail=workspace.querySelector('[data-object-detail]');
  const intro=workspace.querySelector('[data-objects-intro]');
  const image=workspace.querySelector('[data-object-preview]');
  const source=workspace.querySelector('[data-object-source]');
  const operation=workspace.querySelector('[data-object-operation]');
  const clean=workspace.querySelector('[data-object-clean]');
  const save=workspace.querySelector('[data-object-save]');
  const original=workspace.querySelector('[data-object-original]');
  const result=workspace.querySelector('[data-object-result]');
  const close=workspace.querySelector('[data-object-close]');
  let current, preview, path='', busy=false, version=0, browsing=0;
  function message(text,error=false) {operation.textContent=text;operation.classList.toggle('error',error);}
  async function read(response) {
    const data=await response.json();
    if(!response.ok) throw new Error(data.error?.message || data.error || data.detail || 'Operace se nepodařila.');
    return data;
  }
  function controls() {
    clean.disabled=busy || !current;save.disabled=busy || !preview;
    original.disabled=!current;result.disabled=!preview;close.disabled=busy;
    workspace.querySelector('.objects-browser').inert=busy;
    save.hidden=!preview;
  }
  function remember() {
    const query=new URLSearchParams();if(path)query.set('path',path);if(current)query.set('image',current.image);
    history.replaceState(null,'',location.pathname+(query.size ? '?'+query : ''));
  }
  function showResult(show) {
    if(!current || (show && !preview))return;
    const url=show ? preview.preview_url : '/objects/library/source?'+new URLSearchParams({image:current.image,revision:current.revision});
    image.src=url;image.alt=current.name+(show ? ' bez zeleného pozadí' : ' — původní obrázek');
    const alpha=show ? preview.result_alpha_extrema : current.alpha_extrema;
    workspace.querySelector('[data-object-info]').textContent=`${current.width} × ${current.height} px · ${alpha[0]<255 ? 'obsahuje průhlednost' : 'neprůhledný PNG'}`;
    image.hidden=source.hidden=false;source.href=url;
    original.setAttribute('aria-pressed',String(!show));result.setAttribute('aria-pressed',String(show));
  }
  function deselect() {
    version++;current=preview=null;detail.hidden=true;intro.hidden=false;
    for(const button of grid.querySelectorAll('[data-image]'))button.setAttribute('aria-pressed','false');
    workspace.classList.remove('has-object');controls();remember();
  }
  async function openObject(selected) {
    if(busy)return;
    const request=++version;current=preview=null;controls();
    detail.hidden=false;intro.hidden=true;workspace.classList.add('has-object');image.hidden=source.hidden=true;
    workspace.querySelector('[data-object-name]').textContent=selected.split('/').at(-1);
    workspace.querySelector('[data-object-info]').textContent='';message('Načítám objekt…');
    try {
      const info=await read(await fetch('/objects/library/info?'+new URLSearchParams({image:selected})));
      if(request!==version)return;
      current=info;
      for(const button of grid.querySelectorAll('[data-image]'))button.setAttribute('aria-pressed',String(button.dataset.image===selected));
      showResult(false);message('');remember();
    } catch(error) {if(request===version)message(error.message,true);}
    finally {if(request===version)controls();}
  }
  async function browse(folder,keepSelection=false) {
    const request=++browsing;status.textContent='Načítám Objects…';status.classList.remove('error');
    if(!keepSelection)deselect();
    try {
      const data=await read(await fetch('/objects/library?'+new URLSearchParams({path:folder})));
      if(request!==browsing)return;
      path=data.path;remember();folders.replaceChildren();grid.replaceChildren();
      workspace.querySelector('[data-objects-path]').textContent='04_objects'+(path ? '/'+path : '');
      const crumbs=[['Objects','']];let target='';
      for(const part of path.split('/').filter(Boolean)){target+=(target ? '/' : '')+part;crumbs.push([part,target]);}
      for(const [label,value] of crumbs) {
        const button=document.createElement('button');button.type='button';button.textContent=label;
        button.disabled=value===path;button.addEventListener('click',()=>browse(value));folders.append(button);
      }
      for(const entry of data.entries) {
        const button=document.createElement('button');button.type='button';
        const label=document.createElement('span');label.textContent=(entry.kind==='folder' ? '📁 ' : '')+entry.name;
        if(entry.kind==='image') {
          button.dataset.image=entry.image;button.setAttribute('aria-pressed',String(current?.image===entry.image));
          const thumb=document.createElement('img');thumb.alt='';thumb.loading='lazy';
          thumb.src='/objects/library/image?'+new URLSearchParams({image:entry.image});button.append(thumb);
          button.addEventListener('click',()=>openObject(entry.image));
        } else button.addEventListener('click',()=>browse(entry.path));
        button.append(label);grid.append(button);
      }
      status.textContent=data.entries.length ? `${data.entries.length} položek` : 'Tato složka je prázdná.';
    } catch(error) {if(request===browsing){status.textContent=error.message;status.classList.add('error');}}
  }
  original.addEventListener('click',()=>showResult(false));result.addEventListener('click',()=>showResult(true));
  close.addEventListener('click',()=>{if(!busy)deselect();});
  workspace.querySelector('[data-object-backdrop]').addEventListener('change',event=>{
    workspace.querySelector('[data-object-stage]').className='object-large-preview backdrop-'+event.target.value;
  });
  image.addEventListener('error',()=>message('Obrázek se nepodařilo načíst. Otevři objekt znovu.',true));
  clean.addEventListener('click',async()=>{
    if(busy || !current)return;
    busy=true;preview=null;controls();message('Odstraňuji zelené pozadí…');
    try {
      preview=await read(await fetch('/objects/library/background',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({image:current.image,revision:current.revision})}));
      showResult(true);message('Náhled je připravený. Porovnej ho s původním obrázkem a přepiš původní PNG.');
    } catch(error) {showResult(false);message(error.message,true);}
    finally {busy=false;controls();}
  });
  save.addEventListener('click',async()=>{
    if(busy || !current || !preview)return;
    busy=true;controls();message('Přepisuji původní PNG…');
    try {
      const saved=await read(await fetch('/objects/library/background/save',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({image:current.image,revision:current.revision,preview:preview.preview})}));
      busy=false;await browse(path,true);await openObject(saved.image);
      message('Přepsáno: '+saved.name+'.');
    } catch(error) {message(error.message,true);}
    finally {busy=false;controls();}
  });
  const initial=new URLSearchParams(location.search), selected=initial.get('image');
  const start=initial.get('path') || (selected?.startsWith('04_objects/') ? selected.split('/').slice(1,-1).join('/') : '');
  controls();browse(start).then(()=>{if(selected)openObject(selected);});
}

// The book currently has one published character genealogy.
function updateDanielGenealogyLink(){const link=document.querySelector('[data-object-genealogy]');if(!link)return;const path=new URLSearchParams(location.search).get('path')||'';link.hidden=path.split('/')[0]!=='daniel';link.href='/'+(document.body.dataset.profile||'mac')+'/objects/genealogy?subject=daniel';}
updateDanielGenealogyLink();new MutationObserver(updateDanielGenealogyLink).observe(document.querySelector('[data-objects-path]'),{childList:true,subtree:true});
