import {test,expect} from '@playwright/test';

const base='/page/12/window/4';
const initial='Storyboard-only diagonal panel.\nDruhý odstavec s háčky a čárkami.';
const edited='Daniel leze zezadu na skálu.\n\nText obsahuje <úhel> & čárky; nic se nespouští.';
async function saved(request){return (await request.get('/__test__/state')).json();}
async function state(request){return (await request.get(base+'/xml')).json();}
async function open(page,testInfo,mode='layers'){
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/4/${mode}`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await page.getByRole('button',{name:'Upravit textový návrh',exact:true}).click();
  await expect(page.getByRole('textbox',{name:'Textový návrh',exact:true})).toBeEnabled();
}
async function preview(request){
  const response=await request.get(base+'/preview-stack?source_mode=layers');expect(response.ok()).toBe(true);
  const stack=await response.json();
  const rendered=await request.get(base+'/preview-stack/image?'+new URLSearchParams({source_mode:'layers',revision:stack.revision,max_size:200}));
  expect(rendered.ok()).toBe(true);expect(rendered.headers()['content-type']).toContain('image/');
  return rendered.body();
}

test.beforeEach(async({request})=>{
  await request.post('/__test__/reset');await request.post('/__test__/text-proposal');
});

test('editing and cancelling a proposal are read-only in Layers and Composition',async({page,request},testInfo)=>{
  const before=await saved(request),original=await state(request);
  for(const mode of ['layers','composition']){
    await open(page,testInfo,mode);
    await expect(page.locator('[data-proposal-text]')).toHaveValue(initial);
    await expect(page.getByRole('button',{name:'Uložit návrh',exact:true})).toBeDisabled();
    await page.locator('[data-proposal-text]').fill(edited);
    await page.getByRole('button',{name:'Zrušit',exact:true}).click();
    expect(await saved(request)).toEqual(before);expect(await state(request)).toEqual(original);
    await page.locator('[data-proposal-open]').click();
    await expect(page.locator('[data-proposal-text]')).toHaveValue(initial);
    await page.locator('[data-proposal-close]').click();
  }
});

test('hiding and showing the scene text persists without changing its description or artwork',async({page,request},testInfo)=>{
  const before=await saved(request),original=await state(request),previewBefore=await preview(request);
  const neighbor=await (await request.get('/page/12/window/1/xml')).json();
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/4/layers`);
  const hide=page.getByRole('button',{name:'Skrýt text v obrázku',exact:true});
  await expect(hide).toBeEnabled();await expect(hide).toBeInViewport({ratio:1});
  await hide.click();
  const show=page.getByRole('button',{name:'Zobrazit text v obrázku',exact:true});
  await expect(show).toBeEnabled();
  expect((await saved(request)).layers['storyboard-only']).toBe(false);
  expect((await state(request)).xml).toBe(original.xml);
  expect((await preview(request)).equals(previewBefore)).toBe(false);
  await page.reload();await expect(show).toBeEnabled();
  await page.locator('[data-proposal-open]').click();
  await expect(page.locator('[data-proposal-text]')).toHaveValue(initial);
  await page.locator('[data-proposal-close]').click();
  await show.click();await expect(hide).toBeEnabled();
  expect((await preview(request)).equals(previewBefore)).toBe(true);
  const after=await saved(request);
  expect(after.layers).toEqual(before.layers);expect(after.assets).toEqual(before.assets);
  expect(after.usage_created).toBe(false);
  expect((await state(request)).xml).toBe(original.xml);
  expect((await (await request.get('/page/12/window/1/xml')).json()).xml).toBe(neighbor.xml);
});

test('Save changes the displayed proposal and preserves scene, artwork and the other window',async({page,request},testInfo)=>{
  const before=await saved(request),original=await state(request);
  const neighbor=await (await request.get('/page/12/window/1/xml')).json();
  const previewBefore=await preview(request);
  await open(page,testInfo);
  await page.locator('[data-proposal-text]').fill(edited);
  await page.getByRole('button',{name:'Uložit návrh',exact:true}).click();
  await expect(page.locator('.proposal-dialog')).not.toBeVisible();
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  const updated=await state(request),after=await saved(request);
  expect(after.xml_sha256).not.toBe(before.xml_sha256);
  expect(after.assets).toEqual(before.assets);expect(after.layers).toEqual(before.layers);
  expect(after.usage_created).toBe(false);
  expect((await (await request.get('/page/12/window/1/xml')).json()).xml).toBe(neighbor.xml);
  const kept=await page.evaluate(({oldXML,newXML})=>{
    const parser=new DOMParser(),serializer=new XMLSerializer();
    function technical(text){const doc=parser.parseFromString(text,'application/xml');
      for(const instruction of doc.querySelectorAll('window > generation > composition > instruction'))instruction.remove();
      for(const node of doc.querySelectorAll('window > description, window > camera, window > notes, window > generation > decomposition, window > scene > object > *'))node.remove();
      function strip(node){for(const child of [...node.childNodes]){
        if(child.nodeType===3 && !child.textContent.trim())child.remove();else strip(child);
      }}strip(doc);return serializer.serializeToString(doc);}
    return technical(oldXML)===technical(newXML);
  },{oldXML:original.xml,newXML:updated.xml});
  expect(kept).toBe(true);
  const previewAfter=await preview(request);
  expect(previewAfter.equals(previewBefore)).toBe(false);
  await page.locator('[data-proposal-open]').click();
  await expect(page.locator('[data-proposal-text]')).toHaveValue(edited);
  await page.locator('[data-proposal-text]').fill('  \n  ');
  await expect(page.locator('[data-proposal-save]')).toBeDisabled();
  await page.locator('[data-proposal-close]').click();
});

test('a concurrent page edit keeps the draft and requires explicit reload',async({page,request},testInfo)=>{
  await open(page,testInfo);
  await page.locator('[data-proposal-text]').fill(edited);
  const neighbor=await (await request.get('/page/12/window/1/xml')).json();
  neighbor.xml=neighbor.xml.replace('Deterministic test scene.','Souběžná změna jiného okna.');
  expect((await request.put('/page/12/window/1/xml',{data:neighbor})).ok()).toBe(true);
  const concurrent=await saved(request);
  await page.locator('[data-proposal-save]').click();
  await expect(page.locator('[data-proposal-status]')).toContainText('Stránka se změnila');
  await expect(page.locator('[data-proposal-text]')).toHaveValue(edited);
  await expect(page.locator('[data-proposal-save]')).toBeDisabled();
  expect(await saved(request)).toEqual(concurrent);
  await page.getByRole('button',{name:'Zahodit změny a načíst aktuální návrh',exact:true}).click();
  await expect(page.locator('[data-proposal-text]')).toHaveValue(initial);
  await page.locator('[data-proposal-text]').fill(edited);await page.locator('[data-proposal-save]').click();
  await expect(page.locator('.proposal-dialog')).not.toBeVisible();
  expect((await (await request.get('/page/12/window/1/xml')).json()).xml).toContain('Souběžná změna');
});

test('a large window sends only the edited prompt and page revision',async({page,request},testInfo)=>{
  await request.post('/__test__/large-window-history');
  const original=await state(request);expect(Buffer.byteLength(original.xml)).toBeGreaterThan(32768);
  const writes=[];
  page.on('request',r=>{if(r.method()==='PUT' && r.url().endsWith('/composition/proposal'))writes.push(r.postDataJSON());});
  await open(page,testInfo,'composition');await page.locator('[data-proposal-text]').fill(edited);
  await page.locator('[data-proposal-save]').click();
  await expect(page.locator('.proposal-dialog')).not.toBeVisible();
  expect(writes).toEqual([{revision:original.revision,text:edited}]);
  expect(Buffer.byteLength(JSON.stringify(writes[0]))).toBeLessThan(1024);
  const after=await state(request);expect(after.xml).toContain('Archivovaný podklad. '.repeat(4000));
  expect(after.xml).toContain('Text obsahuje &lt;úhel&gt; &amp; čárky');
});

test('an empty Composition displays its text and saving restores the disabled description',async({page,request},testInfo)=>{
  await request.post('/__test__/empty-composition');const before=await saved(request);
  const blank=await (await request.get(base+'/preview-stack?source_mode=composition')).json();
  expect(blank.passes.length).toBeGreaterThan(0);
  await open(page,testInfo,'composition');
  await expect(page.locator('[data-proposal-text]')).toHaveValue(initial);
  await expect(page.locator('[data-proposal-status]')).toContainText('Návrh je uložený');
  expect(await saved(request)).toEqual(before);
  await page.locator('[data-proposal-text]').fill(edited);
  await expect(page.locator('[data-proposal-save]')).toBeEnabled();
  await page.locator('[data-proposal-save]').click();
  await expect(page.locator('.proposal-dialog')).not.toBeVisible();
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  const after=await saved(request);
  expect(after.layers['storyboard-only']).toBe(true);
  expect(after.assets).toEqual(before.assets);expect(after.usage_created).toBe(false);
  await page.locator('[data-proposal-open]').click();
  await expect(page.locator('[data-proposal-text]')).toHaveValue(edited);
  await page.locator('[data-proposal-close]').click();
});

test('one editable description replaces every old pose instruction',async({page,request},testInfo)=>{
  await request.post('/__test__/text-proposal-scene');
  const before=await saved(request),writes=[];
  page.on('request',r=>{if(r.method()==='PUT' && r.url().endsWith('/composition/proposal'))writes.push(r.postDataJSON());});
  await open(page,testInfo,'composition');
  await expect(page.locator('.proposal-dialog textarea')).toHaveCount(1);
  await expect(page.locator('.proposal-dialog [role="tab"]')).toHaveCount(0);
  expect(await saved(request)).toEqual(before);
  await page.locator('[data-proposal-text]').fill(edited);
  await expect(page.locator('[data-proposal-save]')).toBeInViewport({ratio:1});
  await page.locator('[data-proposal-save]').click();
  await expect(page.locator('.proposal-dialog')).not.toBeVisible();
  const updated=await state(request);
  expect(updated.xml).not.toContain('OLD_KNEE');
  expect(updated.xml).not.toContain('<camera');
  expect(updated.xml).toContain('<object id="Daniel" />');
  expect(writes).toEqual([{revision:before.xml_sha256,text:edited}]);
  const after=await saved(request);expect(after.assets).toEqual(before.assets);expect(after.usage_created).toBe(false);
  await page.locator('[data-proposal-open]').click();
  await expect(page.locator('[data-proposal-text]')).toHaveValue(edited);
  await page.locator('[data-proposal-close]').click();
});

test('layer drafts block the proposal editor until saved or cancelled',async({page,request},testInfo)=>{
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/1/layers`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await page.getByRole('button',{name:'Upravit vrstvu P12W1-bedroom',exact:true}).click();
  await page.locator('#layer-x').fill('1');
  await expect(page.locator('[data-proposal-open]')).toBeDisabled();
  await page.locator('[data-tools-close]').click();
  await page.locator('[data-layer-draft-reset]').click();
  await expect(page.locator('[data-proposal-open]')).toBeEnabled();
});
