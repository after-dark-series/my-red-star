'use strict';
// This client consumes the same recommended pose data as the agent API.
window.showObjectConstruction = function(data, params) {
  const $=id=>document.getElementById(id), nodes=new Map(data.nodes.map(n=>[n.id,n]));
  const poses=new Map(data.construction.poses.map(p=>[p.id,p]));
  const make=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e};
  const faceNames={'facial-features':'s obličejem',faceless:'faceless','not-visible':'tvář není vidět','outside-crop':'tvář mimo výřez'};
  const used=p=>p.variants.some(v=>nodes.get(v.node).uses.length);
  const uses=p=>p.variants.flatMap(v=>nodes.get(v.node).uses);
  const windowCount=(items,activeOnly=false)=>new Set(items.filter(u=>!activeOnly||u.active).map(u=>u.window||u.page)).size;
  const sourcePose=poses.get(params.get('pose'))||data.construction.poses.find(p=>p.variants.some(v=>nodes.get(v.node).source===params.get('image')));
  let selected=sourcePose?.id||data.construction.poses.find(p=>p.kind==='pose'&&!p.parent)?.id, scale=.85;
  let expanded=null, showHistory=false, selectedVariant=sourcePose?.variants.find(v=>nodes.get(v.node).source===params.get('image'))?.node||null;
  $('genealogy-status').hidden=true;
  $('genealogy-title').textContent=data.subject.charAt(0).toUpperCase()+data.subject.slice(1)+' · pózy a předlohy';
  $('genealogy-intro').textContent='Kliknutím na kartu rodinu rozbalíš, dalším kliknutím zase sbalíš. Kliknutí na konkrétní variantu otevře její detail.';
  $('focus-label').textContent='Póza';
  $('focus').setAttribute('aria-label','Póza');
  $('proposals').closest('label').hidden=true;
  $('prompts').checked=false;
  $('construction-controls').hidden=false;
  $('view').options[0].textContent='Všechny pózy';
  $('view').options[1].textContent='Předlohy vybrané pózy';
  $('usage').options[0].textContent='Všechny pózy';
  $('genealogy-legend').textContent='G = generace doporučené pózy · Zoom = podrobnost kresby pro tisk · použití zahrnuje vypnuté vrstvy XML';
  if(sourcePose&&sourcePose.kind!=='pose')$('details-toggle').checked=true;
  $('view').value=params.get('view')==='ancestors'||sourcePose?'ancestors':'all';
  const bodyPoses=data.construction.poses.filter(p=>p.kind==='pose');
  $('summary').textContent=`${bodyPoses.length} rodin póz, z toho ${bodyPoses.filter(used).length} použitých · ${windowCount(bodyPoses.flatMap(uses))} oken s vloženou tělovou variantou · ${data.construction.poses.reduce((n,p)=>n+p.variants.length,0)} obrázkových variant uvnitř. Počty zde sledují samostatné PNG v knihovně; celé společné scény mají další výskyty. Zoom je předběžné výtvarné zařazení.`;
  function variants(p, includeHistory=false) {
    return p.variants.filter(v=>includeHistory||v.selection!=='history');
  }
  function representative(p) {
    const zoom=$('drawing-zoom').value, face=$('drawing-face').value;
    return variants(p).filter(v=>(zoom==='all'||v.zoom===Number(zoom))&&(face==='all'||v.face===face))
      .sort((a,b)=>(a.selection!=='preferred')-(b.selection!=='preferred')||(b.face==='facial-features')-(a.face==='facial-features'))[0];
  }
  function options() {
    const previous=$('focus').value||selected;
    $('focus').replaceChildren();
    for(const p of poses.values()) {
      if(p.kind!=='pose'&&!$('details-toggle').checked)continue;
      if($('usage').value==='used'&&!used(p)||$('usage').value==='unused'&&used(p))continue;
      const o=make('option',p.label);o.value=p.id;$('focus').append(o);
    }
    if([...$('focus').options].some(o=>o.value===previous))$('focus').value=previous;
    selected=$('focus').value;
  }
  function imageDetail(d,v) {
    const n=nodes.get(v.node);
    const img=make('img');img.src=n.thumbnail;img.alt=n.label;d.append(img);
    d.append(make('p',`Zoom ${v.zoom} · ${v.calibration==='calibrated'?'ověřený':'předběžné zařazení'}`),make('code',n.source));
    const link=make('a','Otevřít obrázek v Objects ↗','genealogy-object-link');
    link.href='/'+(document.body.dataset.profile||'mac')+'/objects?'+new URLSearchParams({path:n.source.split('/').slice(1,-1).join('/'),image:n.source});d.append(link);
    if(!n.uses.length)d.append(make('p','Zatím nepoužité v komiksu.'));
    for(const u of n.uses){const size=u.print?.sizeMm?.map(x=>x.toLocaleString('cs-CZ',{maximumFractionDigits:1})).join(' × ');d.append(make('p',`${u.window||u.page} · ${u.active?'zapnutá':'vypnutá'} vrstva${size?' · '+size+' mm':''}`))}
    if(v.note)d.append(make('p',v.note));
  }
  function inspect(id,variantId) {
    selected=id;const p=poses.get(id),d=$('detail');
    if(variantId!==undefined)selectedVariant=variantId;
    if(!p.variants.some(v=>v.node===selectedVariant))selectedVariant=null;d.replaceChildren(make('h2',p.label),make('p',`G${p.generation} · ${p.kind==='pose'?'tělová póza':p.kind==='detail'?'navazující detail':'reference identity'}`),make('p',p.description));
    const v=p.variants.find(v=>v.node===selectedVariant)||representative(p),sample=make('div');
    if(v)imageDetail(sample,v);else sample.append(make('p','Pro zvolený Zoom a stav tváře tato póza ještě nemá variantu. Použij dostupnou geometrii jako předlohu nové kresby.','missing-zoom'));
    d.append(sample);
    const policy=data.zoomPolicy.profiles.character;
    const grid=make('div',undefined,'zoom-coverage');
    for(const level of policy.levels){
      const count=variants(p).filter(v=>v.zoom===level.id).length;
      const b=make('button',`Zoom ${level.id} · ${count?count+' '+(count===1?'varianta':count<5?'varianty':'variant'):'chybí'}`,count?'':'missing-zoom');
      b.title=`Výška hlavy ${level.minMm} ${level.maxMm===null?'mm a více':'až méně než '+level.maxMm+' mm'}. ${level.description}`;
      b.onclick=()=>{$('drawing-zoom').value=String(level.id);render()};grid.append(b);
    }
    d.append(make('h3','Pokrytí Zoom'),grid);
    const rule=make('details');rule.append(make('summary','Rozsahy Zoom · výška hlavy při tisku'));
    for(const l of policy.levels)rule.append(make('p',`Zoom ${l.id}: ${l.minMm}${l.maxMm===null?' mm a více':' až < '+l.maxMm+' mm'} · ${l.description}`));d.append(rule);
    d.append(make('h3','Obrázkové varianty'));
    const picker=make('select');picker.setAttribute('aria-label','Varianta pózy');
    const available=variants(p);for(const variant of available){const n=nodes.get(variant.node),o=make('option',`Zoom ${variant.zoom} · ${faceNames[variant.face]} · ${n.label}${variant.selection==='preferred'?' · doporučená':''}`);o.value=variant.node;picker.append(o)}
    if(v)picker.value=v.node;
    picker.onchange=()=>inspect(id,picker.value);d.append(picker);
    const historical=variants(p,true).filter(v=>v.selection==='history');
    if(historical.length){const history=make('details');history.append(make('summary',`Starší opravy a pokusy (${historical.length})`));for(const v of historical){const b=make('button',nodes.get(v.node).label,'relation');b.onclick=()=>inspect(id,v.node);history.append(b)}d.append(history)}
    const recipe=data.construction.prompts.find(r=>r.to===id);
    if(recipe){const det=make('details');det.append(make('summary','Doporučený prompt · '+recipe.label),make('pre',recipe.text));d.append(det)}
    if(p.parent){const b=make('button','Předloha: '+poses.get(p.parent).label,'relation');b.onclick=()=>inspect(p.parent);d.append(b)}
    for(const child of poses.values())if(child.parent===id){const b=make('button','Navazuje: '+child.label,'relation');b.onclick=()=>inspect(child.id);d.append(b)}
    if(p.kind==='pose'){
      const b=make('button','Doporučit předlohu pro tento Zoom');const report=make('p');
      b.onclick=async()=>{b.disabled=true;try{const target={zoom:Number($('drawing-zoom').value==='all'?(v?.zoom||3):$('drawing-zoom').value)};if($('drawing-face').value!=='all')target.face=$('drawing-face').value;
        const response=await fetch('/objects/lineage/recommend',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({subject:data.subject,pose:id,target})});const result=await response.json();if(!response.ok)throw Error(result.error?.message||result.detail||'Doporučení se nepodařilo načíst.');report.textContent=`Předloha: ${result.selected.source}. ${result.selected.needsGeneration?'Připravit novou kresbu nebo ověřit měřítko.':'Dostupná odpovídající varianta.'}`;
      }catch(e){report.textContent=e.message}finally{b.disabled=false}};d.append(b,report);
    }
    const identity=make('details');identity.append(make('summary','Vlastní reference identity'));
    for(const ref of data.references.filter(r=>['body-master','face-master','context-shirt'].includes(r.role))){const n=nodes.get(ref.node);identity.append(make('p',`${ref.role}: ${n.label}`))}d.append(identity);
    const audit=make('details');audit.append(make('summary','Historie vzniku PNG a dochované prompty'));
    const memberIds=new Set(p.variants.map(v=>v.node));
    for(const edge of data.edges.filter(e=>memberIds.has(e.to)&&e.role==='prompt')){const n=nodes.get(edge.from),det=make('details');det.append(make('summary',nodes.get(edge.to).label+' · '+n.label),make('pre',n.text));audit.append(det)}d.append(audit);
    d.scrollTop=0;
    document.querySelectorAll('#graph .node').forEach(e=>e.classList.toggle('selected',e.dataset.id===id));
    document.querySelectorAll('.family-variant').forEach(e=>e.classList.toggle('selected',e.dataset.node===v?.node));
  }
  function zoom(){const g=$('graph');g.style.transform=`scale(${scale})`;$('zoom').textContent=Math.round(scale*100)+' %';$('stage').style.width=parseFloat(g.style.width)*scale+'px';$('stage').style.height=parseFloat(g.style.height)*scale+'px'}
  function render() {
    const graph=$('graph'),svg=$('wires');graph.querySelectorAll('.node').forEach(n=>n.remove());svg.replaceChildren();
    const defs=document.createElementNS(svg.namespaceURI,'defs'),marker=document.createElementNS(svg.namespaceURI,'marker'),tip=document.createElementNS(svg.namespaceURI,'path');
    marker.setAttribute('id','construction-arrow');marker.setAttribute('viewBox','0 0 10 10');marker.setAttribute('refX','9');marker.setAttribute('refY','5');marker.setAttribute('markerWidth','6');marker.setAttribute('markerHeight','6');marker.setAttribute('orient','auto');tip.setAttribute('d','M 0 0 L 10 5 L 0 10 z');tip.setAttribute('fill','#9284a4');marker.append(tip);defs.append(marker);svg.append(defs);
    if(!selected){$('detail').replaceChildren(make('p','V této kategorii nejsou žádné pózy.'));return}
    const keep=new Set([...$('focus').options].map(o=>o.value));
    if($('view').value==='ancestors'){keep.clear();let id=selected;while(id){keep.add(id);id=poses.get(id).parent}}
    const columns=new Map(),positions=new Map();let height=0,width=0;
    const withPrompts=$('prompts').checked,gap=withPrompts?254:94;
    const openPose=keep.has(expanded)?poses.get(expanded):null;
    const columnWidth=col=>openPose?.generation===col?452:196;
    const columnX=col=>{let x=14;for(let i=0;i<col;i++)x+=columnWidth(i)+gap;return x};
    function toggleFamily(id){
      if(selected!==id)selectedVariant=null;
      selected=id;expanded=expanded===id?null:id;showHistory=false;render();
      graph.querySelector(`[data-family-toggle="${id}"]`)?.focus({preventScroll:true});
    }
    for(const p of poses.values()){
      if(!keep.has(p.id))continue;
      const col=p.generation,y=columns.get(col)||14,x=columnX(col),isOpen=expanded===p.id;
      const card=make('div',undefined,'node construction-pose'+(isOpen?' family-open':''));card.dataset.id=p.id;card.style.left=x+'px';card.style.top=y+'px';card.style.width=(isOpen?452:196)+'px';
      const toggle=make('button',undefined,'family-toggle');toggle.type='button';toggle.dataset.familyToggle=p.id;toggle.setAttribute('aria-label',p.label);toggle.setAttribute('aria-expanded',String(isOpen));toggle.setAttribute('aria-controls','family-variants-'+p.id);
      const v=representative(p);if(v){const n=nodes.get(v.node),img=make('img');img.src=n.thumbnail;img.alt='';toggle.append(img)}
      const body=make('div',undefined,'body');body.append(make('b',p.label),make('div',`G${p.generation}${v?' · Zoom '+v.zoom:''}`,'meta'),make('span',used(p)?'Použité v komiksu':'Zatím nepoužité','badge '+(used(p)?'used':'')));
      if(used(p))body.append(make('div',`${windowCount(uses(p))} oken · ${windowCount(uses(p),true)} se zapnutou variantou`,'meta'));
      if(!v)body.append(make('p','Varianta pro tento Zoom chybí','missing-zoom'));
      body.append(make('span',isOpen?'▾ Sbalit rodinu':'▸ Rozbalit varianty','family-disclosure'));
      toggle.append(body);toggle.onclick=()=>toggleFamily(p.id);card.append(toggle);
      const panel=make('div',undefined,'family-variants');panel.id='family-variants-'+p.id;panel.hidden=!isOpen;panel.setAttribute('role','group');panel.setAttribute('aria-label','Varianty rodiny '+p.label);
      if(isOpen){
        const zoom=$('drawing-zoom').value,face=$('drawing-face').value;
        const shown=variants(p,showHistory).filter(v=>(zoom==='all'||v.zoom===Number(zoom))&&(face==='all'||v.face===face));
        const grid=make('div',undefined,'family-variant-grid');
        if(!shown.length)panel.append(make('p','Pro zvolený filtr zatím žádná varianta není.','missing-zoom'));
        for(const variant of shown){
          const n=nodes.get(variant.node),b=make('button',undefined,'family-variant');b.type='button';b.dataset.node=variant.node;b.setAttribute('aria-label','Zobrazit variantu '+n.label);
          const img=make('img');img.src=n.thumbnail;img.alt='';img.loading='lazy';b.append(img,make('b',n.label),make('span',`Zoom ${variant.zoom} · ${faceNames[variant.face]}`,'meta'),make('span',variant.selection==='preferred'?'Doporučená':variant.selection==='history'?'Starší pokus':'Alternativa','meta'));
          b.onclick=()=>inspect(p.id,variant.node);grid.append(b);
        }
        panel.append(grid);
        const historyCount=p.variants.filter(v=>v.selection==='history').length;
        if(historyCount){const history=make('button',showHistory?'Skrýt starší pokusy':`Ukázat i starší pokusy (${historyCount})`,'family-history-toggle');history.type='button';history.setAttribute('aria-expanded',String(showHistory));history.onclick=()=>{showHistory=!showHistory;render();graph.querySelector('.family-history-toggle')?.focus({preventScroll:true})};panel.append(history)}
      }
      card.append(panel);graph.append(card);
      positions.set(p.id,{x,y,h:card.offsetHeight,w:card.offsetWidth});columns.set(col,y+card.offsetHeight+35);height=Math.max(height,y+card.offsetHeight+35);width=Math.max(width,x+card.offsetWidth+20);
    }
    function wire(a,b,dashed=false){const path=document.createElementNS('http://www.w3.org/2000/svg','path'),x1=a.x+a.w,y1=a.y+a.h/2,x2=b.x,y2=b.y+b.h/2;path.setAttribute('d',`M${x1},${y1} C${x1+40},${y1} ${x2-40},${y2} ${x2},${y2}`);path.setAttribute('fill','none');path.setAttribute('stroke','#9284a4');path.setAttribute('stroke-width','2');path.setAttribute('marker-end','url(#construction-arrow)');if(dashed)path.setAttribute('stroke-dasharray','5 4');svg.append(path)}
    for(const recipe of data.construction.prompts){const a=positions.get(recipe.from),b=positions.get(recipe.to);if(!a||!b)continue;wire(a,b,true);
      if(withPrompts){const prompt=make('div',undefined,'node prompt reconstructed construction-prompt');prompt.style.left=(b.x-165)+'px';prompt.style.top=b.y+'px';prompt.setAttribute('role','button');prompt.tabIndex=0;prompt.setAttribute('aria-label',recipe.label);const body=make('div',undefined,'body');body.append(make('b',recipe.label),make('div','Doporučený prompt','meta'));prompt.append(body);const open=()=>{$('detail').replaceChildren(make('h2',recipe.label),make('p','Doporučený postup pro další kreslení'),make('pre',recipe.text))};prompt.onclick=open;prompt.onkeydown=e=>{if(e.key==='Enter')open()};graph.append(prompt);wire({x:b.x-165,y:b.y,h:prompt.offsetHeight,w:prompt.offsetWidth},b)}
    }
    graph.style.width=width+'px';graph.style.height=height+'px';svg.setAttribute('width',width);svg.setAttribute('height',height);inspect(selected);zoom();
  }
  options();render();
  $('usage').onchange=()=>{options();render()};$('focus').onchange=()=>{selected=$('focus').value;render()};
  for(const id of ['view','prompts'])$(id).onchange=render;
  for(const id of ['drawing-zoom','drawing-face'])$(id).onchange=()=>{selectedVariant=null;render()};
  $('details-toggle').onchange=()=>{options();render()};
  $('smaller').onclick=()=>{scale=Math.max(.2,scale-.1);zoom()};$('bigger').onclick=()=>{scale=Math.min(1.6,scale+.1);zoom()};
  $('fit').onclick=()=>{scale=Math.min(1,Math.max(.2,Math.min(($('viewport').clientWidth-40)/parseFloat($('graph').style.width),($('viewport').clientHeight-40)/parseFloat($('graph').style.height))));zoom();$('viewport').scrollTo(0,0)};
};
