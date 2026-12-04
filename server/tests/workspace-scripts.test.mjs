import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {test} from 'node:test';

class Element extends EventTarget {
  constructor(dataset={}) {
    super(); this.dataset=dataset; this.hidden=false; this.disabled=false;
    this.attributes={}; this.children={}; this.style={}; const classes=new Set();
    this.classList={toggle(name,force){const on=force ?? !classes.has(name);if(on)classes.add(name);else classes.delete(name);return on;},
      add(...names){names.forEach(name=>classes.add(name));},remove(...names){names.forEach(name=>classes.delete(name));},contains(name){return classes.has(name);}};
  }
  append(child) { (this.appended ||= []).push(child); }
  querySelector(selector) { return this.children[selector]; }
  querySelectorAll() { return this.links; }
  getAttribute(name) { return this.attributes[name] ?? null; }
  setAttribute(name,value) { this.attributes[name]=value; }
  closest() { return this.label; }
}
const flush = async () => { for (let i=0;i<4;i++) await new Promise(setImmediate); };
function script(file, context) {
  vm.runInNewContext(readFileSync(new URL('../static/'+file,import.meta.url),'utf8'),
    {Event,CustomEvent,TypeError,...context});
}

test('phone carousel keeps thin horizon cards within the viewport so other layers stay reachable',()=>{
  const document=new EventTarget();
  document.querySelector=()=>null; document.querySelectorAll=()=>[];
  document.body={dataset:{profile:'iphone'}};
  const fit=vm.runInNewContext(readFileSync(new URL('../static/workspace.js',import.meta.url),'utf8')+'\nfitWindowCarousel;',{
    document,matchMedia:()=>({matches:false}),getComputedStyle:()=>({rowGap:'3px'})
  });
  for (const width of [320,390,844]) {
    const track=new Element();track.clientWidth=width;track.clientHeight=251;track.closest=()=>null;
    track.children=[[480,9],[480,292],[319,350],[9,480]].map(([naturalWidth,naturalHeight])=>{
      const card=new Element(),thumbnail=new Element();
      card.children=[thumbnail,...[44,28,44].map(offsetHeight=>({offsetHeight}))];
      card.querySelector=selector=>selector==='img' ? {naturalWidth,naturalHeight} : thumbnail;
      card.style.setProperty=(key,value)=>{card.style[key]=value;};
      return card;
    });
    fit(track);
    for (const card of track.children) {
      const cardWidth=parseFloat(card.style['--phone-card-width']);
      assert.ok(cardWidth>=140 && cardWidth<width-10,
        `card width ${cardWidth} must fit the ${width}px track with room to discover the next layer`);
    }
  }
});

function washUI(initial) {
  const panel=new Element({layersLazuraUrl:'/components'});
  const nodes={};
  for (const name of ['generate','visible','python-visible','python-note','status']) {
    nodes[name]=new Element(); panel.children[`[data-layers-lazura-${name}]`]=nodes[name];
  }
  nodes.type=new Element();nodes.type.value='soft';panel.children['[data-lazura-type]']=nodes.type;
  nodes.visible.label=new Element(); nodes.visible.label.children.span=new Element();
  nodes['python-visible'].label=new Element(); nodes['python-visible'].label.children.span=new Element();
  const document=new EventTarget(); document.querySelectorAll=()=>[panel]; document.createElement=()=>new Element();
  const workspace=new Element(), stage=new Element(), progress=new Element();
  const cards=Object.fromEntries(['lazura-ai','lazura-python'].map(role=>[role,new Element()]));
  workspace.querySelector=selector=>selector==='.window-stage' ? stage : selector.startsWith('[data-lazura-card=') ? cards[selector.match(/="(.*?)"/)[1]] : panel.children[selector];
  panel.closest=()=>workspace;
  stage.children['.preview-progress']=progress;
  progress.hidden=true;
  progress.children['[data-preview-message]']=new Element();
  progress.children['[data-preview-retry]']=new Element();
  let finishPreview;
  document.addEventListener('window-layers-lazura-saved',()=>{
    finishPreview=()=>{progress.hidden=true;document.dispatchEvent(new CustomEvent('window-layers-lazura-preview-ready',{detail:{ok:true}}));};
    if (!deferPreview) queueMicrotask(()=>finishPreview());
  });
  const window=new EventTarget(), calls=[], timers=new Map();
  let state=initial, disconnect=false, nextTimer=0, deferPreview=false, deferPatch=false, finishPatch;
  const washes=[];
  const helpers=vm.runInNewContext(readFileSync(new URL('../static/lazura-carousel.js',import.meta.url),'utf8')+'\n({lazuraProgress,lazuraTypePicker});',{
    localStorage:{getItem(){return null;},setItem(){}}
  });
  const flags=new Map();
  const visibility={ready:true,has(){return true;},enabled(key){return flags.get(key) ?? (key==='python' ? !!state.python?.enabled : !!state.lazura?.enabled);},set(keys,enabled){keys.forEach(key=>flags.set(key,enabled));return Promise.resolve();}};
  script('layers-lazura.js',{document,window,visibilityPreview(){return visibility;},
    URLSearchParams,lazuraCarousel(){return {update(...args){washes.push(args);}};},...helpers,
    setTimeout(fn){timers.set(++nextTimer,fn);return nextTimer;},
    clearTimeout(id){timers.delete(id);},
    async fetch(url,options={}) {
      calls.push({url,...options,body:options.body ? JSON.parse(options.body) : null});
      if (options.method==='POST' && disconnect) {
        state={...state,busy:true,jobs:[{id:'ready-job',status:'running'}]};
        if (disconnect==='gateway') return {ok:false,status:502,json:async()=>{throw new SyntaxError('Bad gateway');}};
        throw new TypeError('Connection lost after acceptance');
      }
      if (options.method==='PATCH') {
        if (deferPatch) await new Promise(resolve=>{finishPatch=resolve;});
        const fields=JSON.parse(options.body);
        const key=fields.component==='lazura-python' ? 'python' : 'lazura';
        state={...state,[key]:{available:true,enabled:fields.enabled,keys:[key==='python' ? 'python' : 'ai']},
          jobs:state.jobs.map(job=>({...job,selected:job.id===fields.job}))};
      }
      return {ok:true,json:async()=>state};
    }});
  return {nodes,document,calls,timers,washes,progress,cards,finishPreview(){finishPreview();},
    deferPreview(){deferPreview=true;},deferPatch(){deferPatch=true;},finishPatch(){finishPatch();},
    setState(value){state=value;},disconnect(mode){disconnect=mode || true;}};
}
const empty={revision:'r1',source_available:true,busy:false,jobs:[],
  lazura:{available:false,enabled:false,reason:''}};
const ready={...empty,jobs:[{id:'ready-job',status:'ready',source_matches:true,selected:false,preview_url:'/proof'}]};

test('a proposal requires explicit Add to XML; the visibility checkbox never imports it',async()=>{
  const ui=washUI(ready);await flush();
  assert.equal(ui.nodes.visible.disabled,true);
  assert.ok(ui.calls.every(call=>!call.method));
  const add=ui.cards['lazura-ai'].appended[0];assert.equal(add.hidden,false);
  add.dispatchEvent(new Event('click'));await flush();
  assert.deepEqual(ui.calls.find(call=>call.method==='PATCH').body,
    {revision:'r1',sourceMode:'layers',component:'lazura-ai',washType:'soft',job:'ready-job',enabled:true});
});

test('imported washes toggle only cached preview state',async()=>{
  const ui=washUI({...empty,lazura:{available:true,enabled:false,keys:['ai']},python:{available:true,enabled:true,keys:['python']}});
  await flush();assert.equal(ui.nodes.visible.disabled,false);
  ui.nodes.visible.checked=true;ui.nodes.visible.dispatchEvent(new Event('change'));await flush();
  ui.nodes['python-visible'].checked=false;ui.nodes['python-visible'].dispatchEvent(new Event('change'));await flush();
  assert.equal(ui.nodes.visible.checked,true);assert.equal(ui.nodes['python-visible'].checked,false);
  assert.ok(ui.calls.every(call=>!call.method));assert.equal(ui.progress.hidden,true);
});

test('one generation button still makes exactly one paid POST',async()=>{
  const ui=washUI(empty);await flush();
  ui.nodes.generate.dispatchEvent(new Event('click'));await flush();
  assert.deepEqual(ui.calls.find(call=>call.method==='POST').body,
    {revision:'r1',sourceMode:'layers',component:'lazura-ai',washType:'soft'});
  assert.equal(ui.calls.filter(call=>call.method==='POST').length,1);
});

test('pigment cards stay inspectable while off, use wash-only images and fall back to XML after checkout',async()=>{
  const track=new Element(),workspace=new Element(),stage=new Element(),cards=[];
  track.links=cards;
  workspace.children['.layer-track']=track; workspace.children['.window-stage']=stage;
  stage.children['.sheet image']=new Element();
  const inspected=[],sources=[];
  for (const role of ['lazura-ai','lazura-python']) {
    const card=new Element({lazuraCard:role});
    for (const key of ['[data-lazura-preview]','img','[data-lazura-placeholder]','[data-lazura-state]','label span','input']) card.children[key]=new Element();
    cards.push(card);
  }
  const create=vm.runInNewContext(readFileSync(new URL('../static/lazura-carousel.js',import.meta.url),'utf8')+'\nlazuraCarousel;',{
    URLSearchParams,requestAnimationFrame(fn){fn();},fitWindowCarousel(){},
    referenceInspector(){return {bind(button,reference){button.addEventListener('click',()=>inspected.push(reference()));}};},
    lazyThumbnail(image,source){image.dataset.thumbnailSrc=source;sources.push(source);}
  });
  const carousel=create(workspace,'/page/12/window/1');
  carousel.update('lazura-ai',{enabled:false}, {id:'ai-job'},[],false);
  const ai=cards[0];
  assert.equal(ai.hidden,false);
  assert.equal(ai.dataset.layerKey,''); // An unapplied proposal has no XML position.
  assert.equal(ai.children['[data-lazura-preview]'].disabled,false);
  ai.children['[data-lazura-preview]'].dispatchEvent(new Event('click'));
  assert.match(inspected[0].preview,/kind=wash/);
  assert.match(inspected[0].preview,/max_size=1800/);
  assert.match(sources[0],/max_size=480/);
  assert.equal(ai.children.img.hidden,false); // Lazy loading requires a layout box.
  assert.equal(ai.children.img.style.visibility,'hidden');
  ai.children.img.dispatchEvent(new Event('load'));
  assert.equal(ai.children.img.hidden,false);
  carousel.update('lazura-python',{enabled:false,keys:['python-key'],image:'03_composition/lazura/012_013/P12W1-python-layers.png'},null,[],false);
  cards[1].children['[data-lazura-preview]'].dispatchEvent(new Event('click'));
  assert.equal(cards[1].dataset.layerKey,'python-key');
  assert.match(inspected[1].preview,/\/layers\/image\?key=python-key/);
  assert.equal(cards[1].hidden,false);
  carousel.update('lazura-ai',null,null,[],false);
  assert.equal(ai.hidden,true);
});

test('Layers reads and generates the selected artistic type with one paid POST',async()=>{
  const ui=washUI(empty);await flush();
  ui.nodes.type.value='splattered';ui.nodes.type.dispatchEvent(new Event('change'));await flush();
  assert.match(ui.calls.at(-1).url,/wash_type=splattered/);
  ui.nodes.generate.dispatchEvent(new Event('click'));await flush();
  const posts=ui.calls.filter(call=>call.method==='POST');
  assert.equal(posts.length,1);assert.equal(posts[0].body.washType,'splattered');
});

for (const failure of ['network','gateway']) test(`a lost ${failure} response reconnects without repeating the paid POST`,async()=>{
  const ui=washUI(empty); await flush(); ui.disconnect(failure);
  ui.nodes.generate.dispatchEvent(new Event('click')); await flush();
  assert.equal(ui.nodes.generate.disabled,true);
  assert.equal(ui.timers.size,1);
  [...ui.timers.values()][0](); await flush();
  assert.equal(ui.calls.filter(call=>call.method==='POST').length,1);
  ui.setState(ready); [...ui.timers.values()][0](); await flush();
  assert.equal(ui.cards['lazura-ai'].appended[0].hidden,false);
  assert.equal(ui.calls.filter(call=>call.method==='POST').length,1);
  assert.equal(ui.calls.filter(call=>call.method==='PATCH').length,0);
});

test('source switching locks the whole workspace through save and navigation',async()=>{
  const workspace=new Element({sourceUrl:'/source',readyParts:'layers lazura'});
  const composition=new Element({sourceMode:'composition'}); composition.href='/composition';
  const layers=new Element({sourceMode:'layers'}); layers.href='/layers';
  workspace.links=[composition,layers]; workspace.inert=true;
  workspace.children['[data-source-status]']=new Element();
  const overlay=new Element(); overlay.children['[data-workspace-loading-message]']=new Element();
  const document=new EventTarget(); document.querySelectorAll=()=>[workspace]; document.querySelector=()=>overlay;
  const window=new EventTarget(); let navigated,resolveRead; window.location={assign(url){navigated=url;}};
  const calls=[];
  script('window-render.js',{document,window,async fetch(url,options={}) {
    calls.push({url,...options});
    if (!options.method) await new Promise(resolve=>{resolveRead=resolve;});
    return {ok:true,json:async()=>({revision:'r1',mode:'layers'})};
  }});
  document.dispatchEvent(new CustomEvent('window-workspace-ready',{detail:'layers'}));
  assert.equal(workspace.inert,true);
  document.dispatchEvent(new CustomEvent('window-workspace-ready',{detail:'lazura'}));
  assert.equal(workspace.inert,false);
  composition.dispatchEvent(new Event('click',{cancelable:true}));
  assert.equal(workspace.inert,true); assert.equal(overlay.hidden,false);
  layers.dispatchEvent(new Event('click',{cancelable:true}));
  assert.equal(calls.length,1);
  resolveRead(); await flush();
  assert.equal(calls.length,2); assert.equal(calls[1].method,'PATCH');
  assert.equal(navigated,'/composition'); assert.equal(workspace.inert,true);
});

for (const status of [409,422]) test(`full-page image handles HTTP ${status} without a hanging loader`,async()=>{
  const stage=new Element({pagePreviewUrl:'/page/12?format=webp'});
  const progress=new Element(),proof=new Element(),message=new Element(),retry=new Element();
  stage.links=[proof]; stage.children['.preview-progress']=progress;
  progress.children['[data-preview-message]']=message; progress.children['[data-preview-retry]']=retry;
  const document={querySelectorAll(){return [stage];}}, window=new EventTarget(), calls=[];
  script('page-preview.js',{document,window,AbortController,
    Image:class{async decode(){}},URL:{createObjectURL(){return 'blob:proof';},revokeObjectURL(){}},
    setTimeout(fn,delay){if(delay<25000)queueMicrotask(fn);return 1;},clearTimeout(){},
    async fetch(url,options) {
      calls.push({url,...options});
      if (calls.length===1) return {ok:false,status,json:async()=>({error:{code:'planning_busy',message:'Busy'}})};
      return {ok:true,blob:async()=>new Uint8Array()};
    }});
  await flush();
  assert.ok(calls.every(call=>!call.method));
  if (status===409) {
    assert.equal(calls.length,2); assert.equal(progress.hidden,true);
    assert.equal(proof.getAttribute('href'),'blob:proof');
  } else {
    assert.equal(calls.length,1); assert.equal(progress.hidden,false); assert.equal(retry.hidden,false);
  }
});

test('facing-page loader waits for both pages and retries a failed partner',async()=>{
  const stage=new Element({pagePreviewUrl:'/page/2?format=webp'});
  const left=new Element({previewUrl:'/page/2?format=webp'}),right=new Element({previewUrl:'/page/3?format=webp'});
  const progress=new Element(),message=new Element(),retry=new Element();
  stage.links=[left,right]; stage.children['.preview-progress']=progress;
  progress.children['[data-preview-message]']=message; progress.children['[data-preview-retry]']=retry;
  const document={querySelectorAll(){return [stage];}},window=new EventTarget(),calls=[],revoked=[];
  let finishLeft,failed=true,version=0;
  script('page-preview.js',{document,window,AbortController,Image:class{async decode(){}},
    URL:{createObjectURL(){return `blob:page-${++version}`;},revokeObjectURL(url){revoked.push(url);}},
    setTimeout(){return 1;},clearTimeout(){},async fetch(url) {
      calls.push(url);
      if (url.includes('/2?') && calls.length===1) await new Promise(resolve=>{finishLeft=resolve;});
      if (url.includes('/3?') && failed) return {ok:false,status:422,json:async()=>({detail:'Partner failed'})};
      return {ok:true,blob:async()=>new Uint8Array()};
    }});
  await flush();
  assert.deepEqual(calls,['/page/2?format=webp','/page/3?format=webp']);
  assert.equal(progress.hidden,false); assert.equal(retry.hidden,true);
  finishLeft(); await flush();
  assert.equal(progress.hidden,false); assert.equal(retry.hidden,false);
  assert.ok(left.getAttribute('href')); assert.equal(right.getAttribute('href'),null);
  failed=false; retry.dispatchEvent(new Event('click')); await flush();
  assert.equal(progress.hidden,true); assert.ok(right.getAttribute('href'));
  assert.equal(revoked.length,1);
});
