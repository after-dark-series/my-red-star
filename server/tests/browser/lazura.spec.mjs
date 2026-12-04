import {test,expect} from '@playwright/test';

async function saved(request){return (await (await request.get('/__test__/state')).json());}
async function setChecked(toggle,enabled){await expect(toggle).toBeEnabled();await toggle.setChecked(enabled);await expect(toggle).toBeEnabled();}
async function switchMode(page,mode){
  await page.getByRole('link',{name:'Vybrat režim okna',exact:true}).click();
  await page.getByRole('link',{name:mode==='composition' ? /^Composition/ : /^Layers/}).click();
}
async function pixel(page,ratio=.75){
  return page.locator('.sheet image').evaluate(async(image,ratio)=>{
    const bitmap=new Image();bitmap.src=image.getAttribute('href');await bitmap.decode();
    const canvas=document.createElement('canvas');canvas.width=bitmap.naturalWidth;canvas.height=bitmap.naturalHeight;
    const context=canvas.getContext('2d');context.drawImage(bitmap,0,0);
    return context.getImageData(Math.floor(canvas.width*ratio),Math.floor(canvas.height*ratio),1,1).data[0];
  },ratio);
}

test.beforeEach(async({request,page},testInfo)=>{
  await request.post('/__test__/reset');
  page.on('request',request=>{
    if(request.method()==='POST' && /\/(composition\/components|lazura|composition|object)$/.test(new URL(request.url()).pathname)
        && !testInfo.tags.includes('@mock-generation'))
      throw new Error('A browser regression test must never generate images.');
  });
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/1/layers?style=foglar`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await expect(page.locator('[data-layers-lazura-python-visible]')).toBeEnabled();
});

test.afterEach(async({request,page},testInfo)=>{
  expect((await saved(request)).usage_created).toBe(false);
  if(testInfo.status!==testInfo.expectedStatus){
    const layout=await page.evaluate(()=>Object.fromEntries(['.reader-page','.layer-carousel','.carousel-header','.layer-track','.window-stage','.sheet','.layer-draft-actions'].map(selector=>{
      const element=document.querySelector(selector);if(!element)return [selector,null];const style=getComputedStyle(element);
      return [selector,{rect:element.getBoundingClientRect().toJSON(),rows:style.gridTemplateRows,height:style.height,minHeight:style.minHeight,overflow:style.overflow}];
    })));
    await testInfo.attach('layout.json',{body:JSON.stringify(layout,null,2),contentType:'application/json'});
  }
});

test('wash checkboxes autosave XML and full-page pixels without generation',async({page,request})=>{
  const before=await saved(request),calls=[];
  page.on('request',r=>{if(['POST','PATCH','DELETE'].includes(r.method()))calls.push(r.url());});
  const python=page.locator('[data-layers-lazura-python-visible]'),ai=page.locator('[data-layers-lazura-visible]');
  const washed=await pixel(page);
  await setChecked(python,false);expect(await pixel(page)).toBeGreaterThan(washed+40);
  await setChecked(ai,true);expect(await pixel(page)).toBeLessThan(240);
  const aiOnly=await pixel(page);await setChecked(python,true);expect(await pixel(page)).toBeLessThan(aiOnly-30);
  await setChecked(ai,false);expect(Math.abs(await pixel(page)-washed)).toBeLessThan(3);
  await page.reload();await expect(python).toBeEnabled();await expect(python).toBeChecked();await expect(ai).not.toBeChecked();
  await expect(page.locator('.layer-draft-actions')).toBeHidden();
  expect((await saved(request)).layers).toEqual(before.layers);
  expect(calls).toHaveLength(4);expect(calls.every(url=>url.endsWith('/visibility'))).toBe(true);
});

test('returning after worker completion loads the automatic XML layers and keeps saved visibility',async({page,request})=>{
  const toggle=page.getByRole('checkbox',{name:/^Zobrazit vrstvu /}).nth(1);
  await setChecked(toggle,false);
  const before=await saved(request), washed=await pixel(page), writes=[];
  page.on('request',r=>{if(['POST','PATCH','DELETE'].includes(r.method()))writes.push(r.url());});
  expect((await request.post('/__test__/finish-lazura')).ok()).toBe(true);
  await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
  await expect.poll(()=>pixel(page)).toBeLessThan(washed-40);
  await expect(toggle).not.toBeChecked();
  await expect(page.locator('[data-layers-lazura-python-visible]')).toBeChecked();
  await expect(page.locator('[data-layers-lazura-visible]')).not.toBeChecked();
  await expect(page.getByRole('button',{name:'Přidat do XML',exact:true})).toHaveCount(0);
  await expect(page.locator('.layer-draft-actions')).toBeHidden();
  expect(writes).toEqual([]);
  const after=await saved(request);
  expect(after.xml_sha256).not.toBe(before.xml_sha256);
  await page.reload();
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  expect((await saved(request)).xml_sha256).toBe(after.xml_sha256);
});

test('turning every object off retains its card and needs no Save before toggling washes',async({page,request})=>{
  const before=await saved(request);
  const toggles=page.getByRole('checkbox',{name:/^Zobrazit vrstvu /});
  expect(await toggles.count()).toBe(5);
  const previous=await Promise.all((await toggles.all()).map(toggle=>toggle.isChecked()));
  for(const toggle of await toggles.all())await setChecked(toggle,false);
  expect(await toggles.count()).toBe(5);
  await expect(page.locator('.layer-draft-actions')).toBeHidden();
  const python=page.locator('[data-layers-lazura-python-visible]');
  await setChecked(python,true);await setChecked(python,false);
  for(const [index,toggle] of (await toggles.all()).entries())await setChecked(toggle,previous[index]);
  expect((await saved(request)).assets).toEqual(before.assets);
  await expect(page.locator('.reader-details')).not.toHaveAttribute('open','');
});

test('thumbnail inspection works while off and never changes XML',async({page,request})=>{
  const before=await saved(request);
  await page.getByRole('button',{name:'Zvětšit Lazura · OpenAI',exact:true}).click();
  await expect(page.getByRole('region',{name:'Detail podkladu'}).filter({visible:true})).toBeVisible();
  await page.locator('.layer-track').dispatchEvent('scroll');
  await expect(page.getByRole('region',{name:'Detail podkladu'}).filter({visible:true})).toBeVisible();
  await page.getByRole('button',{name:'Zavřít ×',exact:true}).filter({visible:true}).click();
  expect(await saved(request)).toEqual(before);
  await expect(page.locator('.reader-details')).not.toHaveAttribute('open','');
});

test('Delete separately removes exactly one XML instance and keeps all PNG assets',async({page,request})=>{
  const before=await saved(request);
  await setChecked(page.locator('[data-layers-lazura-python-visible]'),false);
  await setChecked(page.getByRole('checkbox',{name:'Zobrazit vrstvu P12W1-bedroom',exact:true}),false);
  await page.getByRole('button',{name:'Smazat vrstvu z XML P12W1-window',exact:true}).click();
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await expect(page.getByRole('checkbox',{name:/^Zobrazit vrstvu /})).toHaveCount(4);
  const after=await saved(request),expected={...before.layers,bedroom:false,'lazura-python-layers':false};delete expected.window;
  expect(after.layers).toEqual(expected);expect(after.assets).toEqual(before.assets);
  expect(after.layers.bedroom).toBe(false);expect(after.layers['lazura-python-layers']).toBe(false);
});

test('reload retains autosaved visibility without a save prompt or missing layers',async({page,request})=>{
  const before=await saved(request);let dialogs=0;page.on('dialog',async dialog=>{dialogs++;await dialog.dismiss();});
  await setChecked(page.locator('[data-layers-lazura-python-visible]'),false);
  await setChecked(page.getByRole('checkbox',{name:'Zobrazit vrstvu P12W1-bedroom',exact:true}),false);
  await page.reload();await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await expect(page.getByRole('checkbox',{name:'Zobrazit vrstvu P12W1-bedroom',exact:true})).not.toBeChecked();
  await expect(page.locator('[data-layers-lazura-python-visible]')).not.toBeChecked();
  expect(dialogs).toBe(0);expect((await saved(request)).xml_sha256).not.toBe(before.xml_sha256);
});

test('saving position preserves independently autosaved visibility',async({page,request})=>{
  await setChecked(page.locator('[data-layers-lazura-python-visible]'),false);
  await setChecked(page.getByRole('checkbox',{name:'Zobrazit vrstvu P12W1-window',exact:true}),false);
  await page.getByRole('button',{name:'Upravit vrstvu P12W1-bedroom',exact:true}).click();
  await page.locator('#layer-x').fill('1');
  await expect(page.locator('.window-stage .preview-progress')).toBeHidden();
  await page.locator('[data-layer-save]').click();
  await expect(page.locator('.layer-draft-actions')).toBeHidden();
  const state=await saved(request);
  expect(state.layers.window).toBe(false);expect(state.layers['lazura-python-layers']).toBe(false);
  expect(state.positions.bedroom).toBe(1);
});

test('Composition persists each wash across reload',async({page,request})=>{
  await switchMode(page,'composition');await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  const python=page.locator('[data-component-visible="lazura-python"]'),ai=page.locator('[data-component-visible="lazura-ai"]');
  const plain=await pixel(page);
  await setChecked(python,true);expect(await pixel(page)).toBeLessThan(plain-40);
  await setChecked(ai,true);expect(await pixel(page)).toBeLessThan(plain-70);
  await page.reload();await expect(python).toBeEnabled();await expect(python).toBeChecked();await expect(ai).toBeChecked();
  expect((await saved(request)).layers['lazura-python-composition']).toBe(true);
});

test('Composition shows the XML drawing and Layers retains its disabled scene card',async({page,request},testInfo)=>{
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/4/composition?style=storyboard`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await expect(page.locator('.carousel-status')).toContainText('Storyboard · P12W4-03.png');
  const before=await saved(request);
  await expect(page.locator('[data-component-visible="foglar"]')).toHaveCount(0);
  expect(await pixel(page,.25)).toBe(180);expect(await pixel(page,.75)).toBe(255);
  expect(await saved(request)).toEqual(before);
  await switchMode(page,'layers');
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await expect(page.locator('.carousel-status')).toHaveText('Viditelnost se ukládá automaticky.');
  await expect(page.getByRole('checkbox',{name:'Zobrazit vrstvu P12W4-composition',exact:true})).not.toBeChecked();
  await switchMode(page,'composition');
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  expect(await pixel(page,.25)).toBe(180);
});

test('new PNG files cannot override XML; an explicit XML choice changes the drawing',async({page,request},testInfo)=>{
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/4/composition?style=storyboard`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  const before=await saved(request);await request.post('/__test__/foglar');
  await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
  await expect(page.locator('.carousel-status')).toContainText('Storyboard · P12W4-03.png');
  await expect(page.locator('.window-stage .preview-progress')).toBeHidden();
  expect(await pixel(page,.25)).toBe(180);expect((await saved(request)).xml_sha256).toBe(before.xml_sha256);
  const writes=[];page.on('request',r=>{if(r.method()==='PATCH' && r.url().endsWith('/render-source'))writes.push(r.url());});
  await switchMode(page,'composition');
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  const source=await(await request.get('/page/12/window/4/render-source')).json();
  expect(source.image).toBe('03_composition/storyboard/012_013/P12W4-03.png');
  expect(writes).toEqual([]);expect((await saved(request)).xml_sha256).toBe(before.xml_sha256);
  expect(await pixel(page,.25)).toBe(180);
  const result=await request.patch('/page/12/window/4/render-source',{data:{revision:source.revision,mode:'composition',image:'03_composition/foglar/012_013/P12W4.png'}});
  expect(result.ok()).toBe(true);
  await page.reload();await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await expect(page.locator('.carousel-status')).toContainText('Foglar · P12W4.png');
  await expect(page.locator('[data-component-visible="foglar"]')).toHaveCount(0);
  const after=await saved(request);expect(after.layers['storyboard-only']).toBe(false);
  expect(after.assets['03_composition/storyboard/012_013/P12W4-03.png']).toBe(before.assets['03_composition/storyboard/012_013/P12W4-03.png']);
  expect(after.assets['03_composition/foglar/012_013/P12W4.png']).toBeTruthy();
  expect(await pixel(page,.25)).toBe(80);
});

test('both Foglar buttons send their explicit input once and lock during submission', {tag:'@mock-generation'}, async({page,request},testInfo)=>{
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/4/composition?style=storyboard`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  const refs=page.getByRole('button',{name:'Foglar (z referencí)',exact:true});
  const direct=page.getByRole('button',{name:'Storyboard do Foglaru',exact:true});
  await expect(refs).toBeEnabled();await expect(direct).toBeEnabled();
  await expect(direct).toHaveAttribute('title',/P12W4-03.png/);
  const before=await saved(request),submitted=[];let finish;
  // Intercept every paid POST in this test; the real worker is never called.
  await page.route('**/composition/components',async route=>{
    if(route.request().method()!=='POST')return route.continue();
    submitted.push(route.request().postDataJSON());
    await new Promise(resolve=>{finish=resolve;});
    await route.fulfill({status:202,json:{status:'accepted'}});
  });
  for(const [index,inputMode,button] of [[0,'references',refs],[1,'composition',direct]]){
    await button.click();await expect.poll(()=>submitted.length).toBe(index+1);
    expect(submitted[index]).toEqual({revision:expect.stringMatching(/^[a-f0-9]{64}$/),
      component:'foglar',sourceMode:'composition',inputMode});
    await expect(refs).toBeDisabled();await expect(direct).toBeDisabled();
    finish();await expect(refs).toBeEnabled();await expect(direct).toBeEnabled();
  }
  expect(submitted).toHaveLength(2);expect(await saved(request)).toEqual(before);
});

test('direct conversion is disabled when the XML-selected composition file is missing',async({page,request},testInfo)=>{
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await request.post('/__test__/missing-composition');
  await page.goto(`/${profile}/page/12/window/4/composition?style=storyboard`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await expect(page.getByRole('button',{name:'Foglar (z referencí)',exact:true})).toBeEnabled();
  await expect(page.getByRole('button',{name:'Storyboard do Foglaru',exact:true})).toBeDisabled();
  await expect(page.locator('[data-component-status]')).toContainText('Chybí soubor kompozice z XML');
});

test('saved artistic types stay visible and toggle independently of the generation picker after reload',async({page,request})=>{
  await request.post('/__test__/finish-splattered');
  const before=await saved(request),calls=[];
  page.on('request',r=>{if(['POST','PATCH','DELETE'].includes(r.method()))calls.push(r.url());});
  const picker=page.getByRole('combobox',{name:'Typ lazury',exact:true});
  await expect(picker).toBeEnabled();
  await picker.selectOption('splattered');
  await expect(page.locator('[data-lazura-card="lazura-ai"]')).toBeVisible();
  await expect(page.locator('[data-lazura-card="lazura-ai"] label span')).toHaveText('Rozprskaná · OpenAI');
  const ai=page.getByRole('checkbox',{name:'Zobrazit Rozprskaná · OpenAI',exact:true});
  await expect(ai).toBeEnabled();await expect(ai).not.toBeChecked();
  const original=await pixel(page);await setChecked(ai,true);
  expect(await pixel(page)).toBeLessThan(original-40);
  await picker.selectOption('soft');
  await expect(picker).toBeEnabled();
  await expect(page.getByRole('checkbox',{name:'Zobrazit Lazura · Python',exact:true})).toBeChecked();
  await expect(ai).toBeChecked();
  // The saved splattered wash must remain accessible even when the other type
  // is selected for generation, both while on and after switching it off.
  await setChecked(ai,false);await expect(ai).not.toBeChecked();
  await page.reload();await expect(picker).toHaveValue('soft');
  await expect(ai).toBeEnabled();await expect(ai).not.toBeChecked();
  await setChecked(ai,true);await expect(ai).toBeChecked();
  await expect(page.getByRole('checkbox',{name:'Zobrazit Rozprskaná · Python',exact:true})).toBeEnabled();
  await picker.selectOption('splattered');
  await expect(ai).toBeChecked();
  await page.reload();
  await expect(picker).toHaveValue('splattered');
  await expect(ai).toBeEnabled();
  await expect(ai).toBeChecked();
  await expect(page.getByRole('checkbox',{name:'Zobrazit Lazura · Python',exact:true})).toBeChecked();
  expect(await page.getByRole('checkbox',{name:/^Zobrazit (Lazura|Rozprskaná) · (OpenAI|Python)$/}).count()).toBe(4);
  expect((await saved(request)).assets).toEqual(before.assets);expect(calls.every(url=>url.endsWith('/visibility'))).toBe(true);
});

test('Composition sends the selected artistic type to generation @mock-generation',async({page,request})=>{
  await switchMode(page,'composition');
  const picker=page.getByRole('combobox',{name:'Typ lazury',exact:true});
  await expect(picker).toBeEnabled();await picker.selectOption('splattered');
  const button=page.getByRole('button',{name:'Vytvořit lazuru',exact:true});
  await expect(button).toBeEnabled();
  const before=await saved(request);let submitted;
  await page.route('**/composition/components',async route=>{
    if(route.request().method()!=='POST')return route.continue();
    submitted=route.request().postDataJSON();
    await route.fulfill({status:422,contentType:'application/json',body:JSON.stringify({error:'Test bez placeného volání.'})});
  });
  await button.click();
  await expect.poll(()=>submitted?.washType).toBe('splattered');
  expect(submitted.sourceMode).toBe('composition');expect(submitted.component).toBe('lazura-ai');
  expect(await saved(request)).toEqual(before);
});

for (const mode of ['layers','composition']) test(`older washes can be toggled in ${mode} with persistent explicit reuse and no generation`,async({page,request})=>{
  if(mode==='composition'){
    await switchMode(page,mode);
    await expect(page).toHaveURL(/\/composition\?/);
    await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  }
  expect((await request.post('/__test__/change-wash-source')).ok()).toBe(true);
  await page.reload();await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  const ai=page.locator(mode==='layers' ? '[data-layers-lazura-visible]' : '[data-component-visible="lazura-ai"]');
  const python=page.locator(mode==='layers' ? '[data-layers-lazura-python-visible]' : '[data-component-visible="lazura-python"]');
  const status=page.locator(mode==='layers' ? '[data-layers-lazura-status]' : '[data-component-status]');
  await expect(ai).toBeEnabled();await expect(python).toBeEnabled();
  await expect(ai).not.toBeChecked();await expect(python).not.toBeChecked();
  await expect(status).toBeVisible();await expect(status).toContainText('staršího podkladu');
  const before=await saved(request),calls=[];
  page.on('request',r=>{if(['POST','PATCH','DELETE'].includes(r.method()))calls.push(r.url());});
  const plain=await pixel(page);await setChecked(ai,true);const aiOnly=await pixel(page);
  expect(aiOnly).toBeLessThan(plain-20);
  await expect(page.locator('[data-lazura-card="lazura-ai"] [data-lazura-state]')).toHaveText('Zapnuto · starší podklad');
  await setChecked(python,true);expect(await pixel(page)).toBeLessThan(aiOnly-30);
  await setChecked(ai,false);await setChecked(python,false);expect(Math.abs(await pixel(page)-plain)).toBeLessThan(3);
  await expect(page.locator('.layer-draft-actions')).toBeHidden();
  expect((await saved(request)).assets).toEqual(before.assets);expect(calls.every(url=>url.endsWith('/visibility'))).toBe(true);
  await page.reload();await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await expect(ai).not.toBeChecked();await expect(python).not.toBeChecked();
});

test('return to P12 waits for checkbox persistence and shows the saved background',async({page,request},testInfo)=>{
  let finish,started=false;
  await page.route('**/visibility',async route=>{
    started=true;await new Promise(resolve=>{finish=resolve;});await route.continue();
  });
  const toggle=page.getByRole('checkbox',{name:'Zobrazit vrstvu P12W1-bedroom',exact:true});
  await toggle.uncheck();await expect.poll(()=>started).toBe(true);
  await page.getByRole('link',{name:'Zpět na Stránka 12',exact:true}).click();
  await expect(page).toHaveURL(/\/window\/1\/layers/);
  finish();await expect(page).toHaveURL(/\/page\/12$/);
  await expect(page.locator('[data-page-image]')).toHaveAttribute('href',/^blob:/);
  expect(await pixel(page,.25)).toBeGreaterThan(250);
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/1/layers`);
  await expect(toggle).toBeEnabled();await expect(toggle).not.toBeChecked();
  expect((await saved(request)).layers.bedroom).toBe(false);
});

test('a rejected checkbox write restores canonical visibility and reports the error',async({page,request})=>{
  const before=await saved(request);
  await page.route('**/visibility',route=>route.fulfill({status:422,json:{error:{message:'Test: viditelnost nelze uložit.'}}}));
  const toggle=page.getByRole('checkbox',{name:'Zobrazit vrstvu P12W1-bedroom',exact:true});
  await toggle.uncheck();await expect(toggle).toBeEnabled();await expect(toggle).toBeChecked();
  await expect(page.locator('.layer-carousel .carousel-status')).toContainText('viditelnost nelze uložit');
  expect(await saved(request)).toEqual(before);
});

test('the first wash reloads fixed passes when multiply splits the drawing from paper',async({page,request})=>{
  await switchMode(page,'composition');await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await request.post('/__test__/composition-paper');
  await page.reload();await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  const images=[];page.on('request',r=>{if(r.url().includes('/preview-stack/image'))images.push(r.url());});
  const python=page.locator('[data-component-visible="lazura-python"]');
  await setChecked(python,true);await expect(python).toBeChecked();
  expect(images.some(url=>new URL(url).searchParams.get('key')==='fixed:1')).toBe(true);
  const shown=await pixel(page);
  await page.reload();await expect(python).toBeEnabled();await expect(python).toBeChecked();
  expect(Math.abs(await pixel(page)-shown)).toBeLessThan(3);
});
