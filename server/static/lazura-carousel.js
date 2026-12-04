'use strict';

function lazuraTypePicker(panel, base, changed) {
  const select=panel.querySelector('[data-lazura-type]');
  const key='lazura-type:'+base;
  try { const saved=localStorage.getItem(key); if (['soft','splattered'].includes(saved)) select.value=saved; } catch {}
  select.addEventListener('change',()=>{
    try { localStorage.setItem(key,select.value); } catch {}
    changed();
  });
  return {get value(){return select.value;}, lock(value){select.disabled=!!value;}};
}

// Inspect either pigment-only image without changing its visibility in XML.
function lazuraCarousel(workspace, base) {
  const track=workspace.querySelector('.layer-track');
  const stage=workspace.querySelector('.window-stage');
  const inspector=referenceInspector(base,track,'Samostatná lazura bez kresby');
  const items=new Map();
  function register(card, key=card.dataset.lazuraCard) {
    const button=card.querySelector('[data-lazura-preview]'), image=card.querySelector('img');
    const placeholder=card.querySelector('[data-lazura-placeholder]');
    const item={card,button,image,placeholder,ref:null};
    image.addEventListener('load',()=>{
      image.hidden=false; image.style.visibility='visible'; placeholder.hidden=true; card.classList.remove('is-loading','image-missing');
      fitWindowCarousel(track,stage,stage.querySelector('.sheet image'));
    });
    image.addEventListener('error',()=>{
      image.hidden=true; placeholder.hidden=false; placeholder.textContent='Náhled se nepodařilo načíst';
      card.classList.remove('is-loading'); card.classList.add('image-missing');
    });
    inspector.bind(button,()=>item.ref);
    items.set(key,item);
  }
  for (const card of track.querySelectorAll('[data-lazura-card]')) register(card);
  return {register, update(role,value,proposal,jobs,generating=false,paused=false,washType='soft',slot=role) {
    const item=items.get(slot);
    if (!item) return;
    const {card,button,image,placeholder}=item;
    // Only an XML-bound wash has a paint position. An unapplied proposal is
    // displayed after the authored stack, with its existing New proposal label.
    card.dataset.layerKey=proposal ? '' : value?.keys?.[0] || '';
    card.dataset.washType=washType;
    const name=(washType==='splattered' ? 'Rozprskaná' : 'Lazura')+' · '+(role==='lazura-ai' ? 'OpenAI' : 'Python');
    button.setAttribute('aria-label','Zvětšit '+name);
    image.alt=name+' bez kresby';
    card.querySelector('label span').textContent=name;
    card.querySelector('input').setAttribute('aria-label','Zobrazit '+name);
    const selected=jobs.find(job=>job.id===value?.job && job.status==='ready');
    const job=proposal || selected;
    const available=!!job || !!value?.keys?.length;
    const reveal=card.hidden && available;
    card.hidden=!available && !generating;
    if (reveal) requestAnimationFrame(()=>{track.scrollTop=0;track.scrollLeft=0;});
    button.disabled=!available;
    if (!available) {
      placeholder.hidden=false; image.hidden=true;
      placeholder.textContent=generating ? 'Připravuji lazuru…' : 'Zatím není';
      card.classList.toggle('is-loading',generating);
      return;
    }
    function source(size) {
      return job ? base+'/lazura/image?'+new URLSearchParams({job:job.id,kind:'wash',format:'webp',max_size:size})
        : base+'/layers/image?'+new URLSearchParams({key:value.keys[0],image:value.image,format:'webp',max_size:size});
    }
    item.ref={name,image:value?.image || '',preview:source(1800)};
    const thumbnail=source(480);
    if (image.getAttribute('src')!==thumbnail && image.dataset.thumbnailSrc!==thumbnail) {
      // The observer needs a layout box while the image is being loaded.
      image.hidden=false; image.style.visibility='hidden'; placeholder.hidden=false; placeholder.textContent='Načítám lazuru…';
      card.classList.add('is-loading');
      lazyThumbnail(image,thumbnail,track);
    }
    card.classList.toggle('layer-off',!value?.enabled || !!proposal);
    card.querySelector('[data-lazura-state]').textContent=paused && value?.enabled ? 'Pracovní náhled' : proposal ? 'Nový návrh' : value?.reason
      ? value?.enabled ? 'Zapnuto · starší podklad' : 'Starší podklad' : value?.enabled ? 'Zapnuto' : 'Vypnuto';
  }};
}

function lazuraProgress(stage,text,error=false) {
  if (!stage) return;
  const progress=stage.querySelector('.preview-progress');
  stage.setAttribute('aria-busy',String(!error));
  progress.hidden=false; progress.classList.toggle('preview-error',error);
  progress.querySelector('[data-preview-message]').textContent=text;
  progress.querySelector('[data-preview-retry]').hidden=!error;
}
