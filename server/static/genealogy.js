'use strict';
(async()=>{
const status=document.getElementById('genealogy-status'), params=new URLSearchParams(location.search);
const embedded=document.getElementById('data');
let data;
if(embedded){data=JSON.parse(embedded.textContent)}else{
  const subject=params.get('subject');
  const response=await fetch('/objects/lineage?'+new URLSearchParams({subject:subject||''}));
  data=await response.json();
  if(!response.ok)throw new Error(data.error?.message||data.error||data.detail||'Genealogii se nepodařilo načíst.');
}
if(data.construction){window.showObjectConstruction(data,params);return}
// Keep the complete provenance in XML; this view follows only current Corbusier
// artwork and the prompts that directly produce it. Do not bridge hidden inputs.
const displayStyle=data.construction?.style||'foglar';
const corbusier=new Set(data.nodes.filter(n=>n.type==='image'&&n.style===displayStyle&&!['support','archive'].includes(n.scope)&&!n.archivedInput).map(n=>n.id));
const relatedPrompts=new Set(data.edges.filter(e=>corbusier.has(e.to)&&e.role==='prompt').map(e=>e.from));
const visible=new Set([...corbusier,...relatedPrompts]);
data={...data,nodes:data.nodes.filter(n=>visible.has(n.id)),edges:data.edges.filter(e=>visible.has(e.from)&&visible.has(e.to)),references:data.references.filter(r=>visible.has(r.node)),order:data.order.filter(id=>visible.has(id))};
const nodes=new Map(data.nodes.map(n=>[n.id,n]));
status.hidden=true;
document.getElementById('genealogy-title').textContent='Genealogie · '+data.subject+' · '+displayStyle;

const $=id=>document.getElementById(id), incoming=id=>data.edges.filter(e=>e.to===id), outgoing=id=>data.edges.filter(e=>e.from===id);
const roles={source:'předloha',parent:'přímý předek',identity:'identita těla',face:'identita tváře',style:'rukopis / oděv',context:'kontext scény',prompt:'prompt',geometry:'geometrie'};
const certainty={documented:'doloženo',inferred:'odhad',proposed:'rekonstrukce'};let scale=1, selected;
const active=n=>n.uses.some(u=>u.active), used=n=>n.usageState==='used';
const title=n=>(used(n)?'Použité':'Nepoužité')+' / '+n.label;
const pictures=data.nodes.filter(n=>n.type==='image');
function options(){
  const previous=$('focus').value;
  $('focus').replaceChildren();
  for(const n of pictures.filter(n=>$('usage').value==='all'||n.usageState===$('usage').value).sort((a,b)=>Number(used(b))-Number(used(a))||title(a).localeCompare(title(b)))){
    const o=document.createElement('option');o.value=n.id;o.textContent=title(n);$('focus').append(o);
  }
  if([...$('focus').options].some(o=>o.value===previous))$('focus').value=previous;
}
options();
const requested=pictures.find(n=>n.source===params.get('image'));
const first=requested||nodes.get(data.references.find(r=>r.role==='body-master')?.node)||pictures.find(active)||pictures[0];
if(first)$('focus').value=first.id;
$('view').value=params.get('view')==='ancestors'||requested?'ancestors':'all';
$('summary').textContent=`${pictures.filter(used).length} použitých v komiksu · ${pictures.filter(n=>!used(n)).length} zatím nepoužitých · ${data.nodes.filter(n=>n.type==='prompt').length} promptů. Použité = vložené do renderových vrstev XML, včetně vypnutých. Velikost se počítá z konkrétního umístění.`;
function el(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e}
function state(n){
  if(n.type==='prompt')return n.origin==='recorded'?'Dochovaný prompt':'Domyšlený prompt';
  if(n.scope==='support')return 'Stylový podklad';if(n.archivedInput)return 'Původní archivovaný vstup';
  return used(n)?'Použité v komiksu':'Zatím nepoužité v komiksu';
}
const mm=value=>value.toLocaleString('cs-CZ',{maximumFractionDigits:1});
function heightRange(n){
  const heights=n.uses.map(u=>u.print?.sizeMm?.[1]).filter(v=>v>0);
  if(!heights.length)return '';
  const min=Math.min(...heights),max=Math.max(...heights);
  return `Výška v tisku ${mm(min)}${Math.abs(max-min)>.1?'–'+mm(max):''} mm`;
}
function focusOn(id){
  if(![...$('focus').options].some(o=>o.value===id)){$('usage').value='all';options()}
  $('focus').value=id;$('view').value='ancestors';render();
}
function inspect(id){
  selected=id;const n=nodes.get(id),d=$('detail');d.replaceChildren(el('h2',n.label));
  if(n.thumbnail){const img=el('img');img.src=n.thumbnail;img.alt=n.label;d.append(img)}
  d.append(el('p',state(n),used(n)?'status':''));
  if(n.type==='image'){
    d.append(el('code',n.source));
    if(n.source.startsWith('04_objects/')){
      const link=el('a','Otevřít v Objects ↗');link.className='genealogy-object-link';
      link.href='/'+(document.body.dataset.profile||'mac')+'/objects?'+new URLSearchParams({path:n.source.split('/').slice(1,-1).join('/'),image:n.source});d.append(link);
    }

    const referenceNames={'body-master':'Hlavní tělový avatar','face-master':'Vlastní reference tváře','context-shirt':'Reference rukopisu a černého trička pro navazující záběry','historical-front':'Starší čelní avatar'};
    for(const r of data.references.filter(r=>r.node===id))d.append(el('p',referenceNames[r.role]||r.role));
    d.append(el('h3','Použití a skutečná velikost v tisku'));
    if(!n.uses.length)d.append(el('p','Zatím není vložené jako vrstva stránky. Tisková velikost se určí až pro konkrétní použití.'));if(n.sourceAvailable===false)d.append(el('p','Archivní vstup: místní PNG záloha zde není dostupná; jeho hash a vazby jsou zachované.'));
    for(const u of n.uses){
      const p=u.print;
      d.append(el('h3',`${u.window||u.page} · ${u.active?'vrstva zapnutá':'vrstva vypnutá'}`));
      if(p?.sizeMm){
        d.append(el('p',`${mm(p.sizeMm[0])} × ${mm(p.sizeMm[1])} mm${u.active?'':' při zapnutí'} · ${mm(p.pageHeightFraction*100)} % výšky stránky`));
        if(p.descriptionOnly)d.append(el('p','Vrstva nyní zobrazuje textový popis. Uvedená velikost patří obrázku v tomto umístění.'));
      }else d.append(el('p','Rozměr tohoto efektu se zatím neměří.'));
      d.append(el('code',`${u.sourceXml} · ${u.key}`));
    }
    if(n.uses.length)d.append(el('p','Rozměr zahrnuje vlastní ořez a průhledné okolí se nezapočítává. U neprůhledného pozadí nebo spojené scény zahrnuje celý jejich rozsah. Další vrstvy mohou část kresby zakrýt.'));
    d.append(el('h3','Kresba pro výsledné měřítko'),el('p',data.drawingPolicy||'Míru zjednodušení navrhuj podle konkrétní velikosti v tisku. Malá figura potřebuje několik nosných tahů; vyšší počet pixelů není důvodem přidávat detaily.'));
    const technical=el('details');technical.append(el('summary','Technické rozlišení a starší evidence'));
    technical.append(el('p',`${n.width} × ${n.height} px · ${n.face}`));
    for(const u of n.uses){const p=u.print;if(p?.effectivePpi)technical.append(el('p',`${u.window||u.page}: ${Math.round(Math.min(...p.effectivePpi))} PPI${p.samplingVerified?' · doložené vzorkování':' · horní odhad z pixelové mřížky'}`))}
    technical.append(el('p',`Dřívější katalogový stav: ${n.status}; záznam hodnocení: ${n.review}. Zařazení mezi použité se řídí výskytem ve vrstvách XML.`));d.append(technical);
    const focus=el('button','Zobrazit rodokmen tohoto obrázku');focus.onclick=()=>focusOn(id);d.append(focus);
  }else{
    d.append(el('pre',n.text));
    if(n.origin==='reconstructed')d.append(el('p','Návrh receptu vytvořený při rekonstrukci. Není záznamem původně použitého zadání.'));
  }
  if(n.note)d.append(el('p',n.note));d.append(el('h3','Vstupy'));
  for(const e of incoming(id)){const b=el('button',`${roles[e.role]} · ${certainty[e.certainty]} → ${nodes.get(e.from).label}`,'relation');b.onclick=()=>inspect(e.from);d.append(b);if(e.note)d.append(el('p',e.note))}
  d.append(el('h3','Navazující obrázky'));
  for(const e of outgoing(id)){const b=el('button',`${nodes.get(e.to).label} · ${certainty[e.certainty]}`,'relation');b.onclick=()=>inspect(e.to);d.append(b)}
  d.append(el('h3','Doklady a otisk'),el('code',n.sha256));
  const evidenceIds=new Set((n.evidence||'').split(' ').concat(incoming(id).flatMap(e=>e.evidence.split(' '))));
  for(const key of evidenceIds){const ev=data.evidence[key];if(!ev)continue;const det=el('details');det.append(el('summary',`${ev.source}${ev.locator?' · '+ev.locator:''}`),el('pre',ev.excerpt));if(ev.state!=='available')det.append(el('p','Původní soubor chybí nebo se změnil; zobrazen je uložený výňatek.'));d.append(det)}
  document.querySelectorAll('.node').forEach(e=>e.classList.toggle('selected',e.dataset.id===id));
}
function render(){const focus=$('focus').value;if(!focus){$('graph').querySelectorAll('.node').forEach(n=>n.remove());$('wires').replaceChildren();$('detail').replaceChildren(el('p','V této kategorii zatím nejsou žádné obrázky.'));return}const accepted=data.edges.filter(e=>$('proposals').checked||e.certainty==='documented');
const roots=$('view').value==='all'?pictures.filter(n=>$('usage').value==='all'||n.usageState===$('usage').value).map(n=>n.id):[focus];
const keep=new Set(roots);let pending=[...roots];
while(pending.length){const id=pending.pop();for(const e of accepted.filter(e=>e.to===id)){if(!keep.has(e.from)){keep.add(e.from);pending.push(e.from)}}}
for(const id of [...keep]){const n=nodes.get(id);if((!$('prompts').checked&&n.type==='prompt'))keep.delete(id)}const edges=accepted.filter(e=>keep.has(e.from)&&keep.has(e.to)), order=data.order.filter(id=>keep.has(id)), depth=new Map();for(const id of order)depth.set(id,Math.max(0,...edges.filter(e=>e.to===id).map(e=>(depth.get(e.from)||0)+1)));const cols=new Map();for(const id of order){const k=depth.get(id);if(!cols.has(k))cols.set(k,[]);cols.get(k).push(id)}const graph=$('graph'),svg=$('wires');graph.querySelectorAll('.node').forEach(n=>n.remove());svg.replaceChildren();const pos=new Map();let maxH=0;for(const [col,ids] of cols){let y=10;for(const id of ids){const n=nodes.get(id),card=el('div',undefined,'node '+(n.type==='prompt'?'prompt ':'')+(n.origin==='reconstructed'?'reconstructed':''));card.dataset.id=id;card.style.left=col*260+'px';card.style.top=y+'px';card.tabIndex=0;card.setAttribute('role','button');card.setAttribute('aria-label',n.label);if(n.type==='image'&&n.thumbnail){const img=el('img');img.src=n.thumbnail;img.alt='';card.append(img)}const body=el('div',undefined,'body');body.append(el('b',n.label));body.append(el('div',n.type==='image'?n.style:state(n),'meta'));if(n.type==='prompt')body.append(el('div',n.text,'excerpt'));else{body.append(el('span',state(n),'badge '+(used(n)?'used':'')));if(used(n))body.append(el('div',active(n)?'Některá vrstva zapnutá':'Všechny vrstvy vypnuté','meta'));if(heightRange(n))body.append(el('div',heightRange(n),'meta'));}card.append(body);card.onclick=()=>inspect(id);card.ondblclick=()=>{if(n.type==='image')focusOn(id)};card.onkeydown=e=>{if(e.key==='Enter')inspect(id)};graph.append(card);const h=card.offsetHeight;pos.set(id,{x:col*260,y,h});y+=h+24}maxH=Math.max(maxH,y)}const width=Math.max(...[...depth.values()])+1;graph.style.width=width*260+'px';graph.style.height=maxH+'px';svg.setAttribute('width',width*260);svg.setAttribute('height',maxH);for(const e of edges){const a=pos.get(e.from),b=pos.get(e.to),path=document.createElementNS('http://www.w3.org/2000/svg','path'),x1=a.x+196,y1=a.y+a.h/2,x2=b.x,y2=b.y+b.h/2;path.setAttribute('d',`M${x1},${y1} C${x1+35},${y1} ${x2-35},${y2} ${x2},${y2}`);path.setAttribute('fill','none');path.setAttribute('stroke',e.certainty==='documented'?'#5d8170':e.certainty==='inferred'?'#b37a33':'#9284a4');path.setAttribute('stroke-width','1.8');if(e.certainty!=='documented')path.setAttribute('stroke-dasharray',e.certainty==='inferred'?'7 4':'2 4');const t=document.createElementNS('http://www.w3.org/2000/svg','title');t.textContent=roles[e.role]+' · '+certainty[e.certainty];path.append(t);svg.append(path);const arrow=document.createElementNS('http://www.w3.org/2000/svg','path');arrow.setAttribute('d',`M${x2-7},${y2-4} L${x2},${y2} L${x2-7},${y2+4}`);arrow.setAttribute('fill','none');arrow.setAttribute('stroke',path.getAttribute('stroke'));svg.append(arrow)}inspect(focus);zoom()}
function zoom(){
 const g=$('graph');g.style.transform=`scale(${scale})`;$('zoom').textContent=Math.round(scale*100)+' %';
 $('stage').style.width=Math.ceil(parseFloat(g.style.width)*scale)+'px';
 $('stage').style.height=Math.ceil(parseFloat(g.style.height)*scale)+'px';
}
function fit(){
 const g=$('graph'),v=$('viewport');
 scale=Math.min(1,Math.max(.12,Math.min((v.clientWidth-40)/parseFloat(g.style.width),(v.clientHeight-40)/parseFloat(g.style.height))));
 zoom();v.scrollTo(0,0);
}

$('usage').addEventListener('change',()=>{options();render()});$('focus').addEventListener('change',()=>{$('view').value='ancestors';render()});$('fit').addEventListener('click',fit);for(const id of ['view','prompts','proposals'])$(id).addEventListener('change',render);$('smaller').onclick=()=>{scale=Math.max(.12,scale-.1);zoom()};$('bigger').onclick=()=>{scale=Math.min(1.6,scale+.1);zoom()};render();
scale=.65;zoom();
window.addEventListener('resize',()=>zoom());
})().catch(error=>{
 const status=document.getElementById('genealogy-status');status.hidden=false;status.classList.add('error');status.textContent=error.message;
});

