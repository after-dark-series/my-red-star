'use strict';
// Metadata editor: preview/save never invokes an image model.
window.openCreation=async function(base,key) {
  const query=key?'?'+new URLSearchParams({key}):'';
  async function json(response){const data=await response.json();if(!response.ok)throw Error(data.error?.message||data.detail||'Podklad se nepodařilo načíst.');return data;}
  const dialog=document.createElement('dialog');dialog.className='creation-dialog';
  const heading=document.createElement('h2');heading.textContent=key?'Draft a storyboard vrstvy':'Draft a storyboard kompozice';
  const note=document.createElement('p');note.textContent='Pro další kresbu: tento storyboard + draft + styl + vlastní kanonické avatary.';
  const status=document.createElement('p');status.role='status';status.textContent='Načítám…';
  const close=document.createElement('button');close.type='button';close.textContent='Zavřít';close.onclick=()=>dialog.close();
  dialog.append(heading,note,status,close);document.body.append(dialog);dialog.showModal();
  let previewUrl,controller,timer;
  dialog.addEventListener('close',()=>{clearTimeout(timer);controller?.abort();if(previewUrl)URL.revokeObjectURL(previewUrl);dialog.remove();});
  try {
    const data=await json(await fetch(base+query));const value=data.creation;let dirty=false;
    status.textContent=value.storyboard.image?'Vybraný obrazový storyboard. Draft upřesňuje děj; kánon drží podobu.':'Obrazový storyboard dosud není vybraný. Souřadnice a klouby níže jsou jen pomocná osnova.';
    const label=document.createElement('label');label.textContent='Stručný draft (nejvýše 600 znaků)';
    const draft=document.createElement('textarea');draft.maxLength=600;draft.rows=5;draft.value=value.draft;label.append(draft);
    const preview=document.createElement('img');preview.alt='Vybraný zjednodušený obrazový storyboard';
    const sourceLabel=document.createElement('label');sourceLabel.textContent='Obrazový storyboard — existující obrysová kresba PNG';
    const source=document.createElement('input');source.type='text';source.value=value.storyboard.image||'';source.placeholder='04_objects/adela/foglar/nazev-kresby.png';sourceLabel.append(source);
    const explanation=document.createElement('p');explanation.textContent='Celá čitelná kresba postavy nebo scény: skutečné obrysy, ruce a oděv, minimum stínování, případně bez tváře. Geometrické schéma ji nenahrazuje.';
    const table=document.createElement('table');const header=document.createElement('tr');
    for(const text of ['Prvek','Druh','X','Y','Šířka','Výška','Póza','Směr']){const th=document.createElement('th');th.textContent=text;header.append(th);}table.append(header);
    function update(){dirty=true;value.draft=draft.value;status.textContent='Neuložené zadání. Náhled se mění, kresba zůstává stejná.';clearTimeout(timer);timer=setTimeout(draw,200);}
    async function draw(){controller?.abort();controller=new AbortController();try{const response=await fetch(base+'/preview',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(value),signal:controller.signal});if(!response.ok){await json(response);return;}const url=URL.createObjectURL(await response.blob());if(previewUrl)URL.revokeObjectURL(previewUrl);previewUrl=url;preview.src=url;}catch(error){if(error.name!=='AbortError')status.textContent=error.message;}}
    draft.addEventListener('input',update);
    source.addEventListener('input',()=>{if(source.value.trim())value.storyboard.image=source.value.trim();else delete value.storyboard.image;update();});
    for(const entity of value.storyboard.entities){const row=document.createElement('tr'),jointInputs=[];
      for(const field of ['id','kind','x','y','width','height','pose','facing']){const cell=document.createElement('td');let input;
        const options={kind:['character','background','prop','layout'],pose:['none','standing','seated','walking','bending','kneeling','raised-arm','arms-crossed','waistband','detail'],facing:['front','left','right','rear']}[field];
        if(options){input=document.createElement('select');for(const option of options){const el=document.createElement('option');el.value=option;el.textContent=option;input.append(el);}input.value=entity[field]||(field==='facing'?'front':'none');}
        else{input=document.createElement('input');input.type=['x','y','width','height'].includes(field)?'number':'text';input.step='any';input.value=entity[field];}
        input.setAttribute('aria-label',`${entity.id}: ${field}`);input.oninput=()=>{
          const previous=entity[field],next=input.type==='number'?Number(input.value):input.value;
          if(entity.joints&&['x','y','width','height'].includes(field)){
            const axis=['x','width'].includes(field)?0:1,origin=entity[axis===0?'x':'y'];
            for(const point of Object.values(entity.joints))point[axis]=field==='x'||field==='y'?point[axis]+next-previous:origin+(point[axis]-origin)*next/previous;
            for(const control of jointInputs)control.input.value=control.point[control.axis];
          }
          entity[field]=next;update();
        };cell.append(input);row.append(cell);
      }table.append(row);
      if(entity.joints){
        const detail=document.createElement('tr'),cell=document.createElement('td');cell.colSpan=8;
        const title=document.createElement('strong');title.textContent=`${entity.id}: polohy kloubů`;cell.append(title);
        const joints=document.createElement('table'),head=document.createElement('tr');
        for(const text of ['Kloub','X','Y']){const th=document.createElement('th');th.textContent=text;head.append(th);}joints.append(head);
        const names={head:'Hlava',neck:'Krk',shoulder:'Rameno',elbow:'Loket',wrist:'Zápěstí',hip:'Kyčel',knee:'Koleno',ankle:'Kotník',toe:'Chodidlo'};
        for(const [name,point]of Object.entries(entity.joints)){
          const line=document.createElement('tr'),label=document.createElement('td'),[part,side]=name.split('_');label.textContent=(names[part]||part)+(side==='left'?' — levé':side==='right'?' — pravé':'');line.append(label);
          for(let axis=0;axis<2;axis++){const td=document.createElement('td'),input=document.createElement('input');input.type='number';input.step='any';input.value=point[axis];jointInputs.push({input,point,axis});input.setAttribute('aria-label',`${entity.id}: ${name} ${axis===0?'X':'Y'}`);input.oninput=()=>{point[axis]=Number(input.value);update();};td.append(input);line.append(td);}joints.append(line);
        }
        cell.append(joints);detail.append(cell);table.append(detail);
      }
    }
    const boardSize=document.createElement('p');boardSize.textContent=`Plátno ${value.storyboard.width} × ${value.storyboard.height}. Pomocné souřadnice rozvržení; nejde o vlastní obrazovou kresbu.`;
    const save=document.createElement('button');save.type='button';save.textContent='Uložit zadání';
    save.onclick=async()=>{save.disabled=true;try{value.draft=draft.value;const result=await json(await fetch(base+query,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({revision:data.revision,creation:value})}));data.revision=result.revision;status.textContent='Zadání uloženo. Kresba zůstala beze změny.';location.reload();}catch(error){status.textContent=error.message;}finally{save.disabled=false;}};
    const inputs=document.createElement('button');inputs.type='button';inputs.textContent='Ukázat generační vstupy';
    const details=document.createElement('pre');details.hidden=true;
    inputs.onclick=async()=>{if(dirty){status.textContent='Nejdřív ulož zadání. Generační vstupy vždy vycházejí z uloženého draftu a storyboardu.';return;}try{const result=await json(await fetch(base+'/inputs'+query));details.hidden=false;details.textContent=result.prompt+'\n\n'+result.references.map(r=>`${r.role}: ${r.image}`).join('\n');}catch(error){status.textContent=error.message;}};
    dialog.insertBefore(label,close);dialog.insertBefore(sourceLabel,close);dialog.insertBefore(explanation,close);dialog.insertBefore(boardSize,close);dialog.insertBefore(preview,close);dialog.insertBefore(table,close);dialog.insertBefore(save,close);dialog.insertBefore(inputs,close);dialog.insertBefore(details,close);await draw();
  }catch(error){status.textContent=error.message;}
};
for(const button of document.querySelectorAll('[data-creation-url]'))button.addEventListener('click',()=>window.openCreation(button.dataset.creationUrl));
