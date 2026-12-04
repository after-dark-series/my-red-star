import {test,expect} from '@playwright/test';

const base='/page/12/window/4',output='03_composition/foglar/012_013/P12W4-02.png';
async function saved(request){return (await request.get('/__test__/state')).json();}
async function ready(page){await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');}
async function pixel(image){return image.evaluate(async img=>{
  await img.decode();const canvas=document.createElement('canvas');canvas.width=img.naturalWidth;canvas.height=img.naturalHeight;
  const ctx=canvas.getContext('2d');ctx.drawImage(img,0,0);
  return [...ctx.getImageData(Math.floor(canvas.width*.2),Math.floor(canvas.height*.2),1,1).data];
});}
function expectedDrawing(actual){for(const [index,value] of [40,80,120,255].entries())expect(Math.abs(actual[index]-value)).toBeLessThanOrEqual(3);}
async function open(page,testInfo){
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/4/composition?style=foglar`);await ready(page);
}
async function inspect(page){
  await page.getByRole('button',{name:'Prohlédnout návrh',exact:true}).click();
  await expect(page.locator('[data-review-image]')).toBeVisible();
  await expect(page.getByRole('button',{name:'Použít Foglar v XML',exact:true})).toBeEnabled();
}
test.beforeEach(async({request,page})=>{
  await request.post('/__test__/reset');
  page.on('request',r=>{if(r.method()==='POST' && r.url().endsWith('/composition/components'))throw new Error('Review must never generate artwork.');});
});

test('a pending drawing has its own thumbnail and loaded window preview before it can be used',async({page,request},testInfo)=>{
  await request.post('/__test__/text-proposal');await request.post('/__test__/finish-drawing');
  const before=await saved(request);await open(page,testInfo);
  const card=page.locator('.composition-proposal-card');await expect(card).toBeVisible();
  expectedDrawing(await pixel(card.locator('img')));
  await expect(page.getByRole('button',{name:'Použít Foglar v XML',exact:true})).not.toBeVisible();
  await inspect(page);
  await expect(page.locator('[data-review-name]')).toHaveText('P12W4-02.png');
  expectedDrawing(await pixel(page.locator('[data-review-image]')));
  await expect(page.locator('[data-review-original]')).toHaveAttribute('href',new RegExp(encodeURIComponent(output)));
  await expect(page.locator('[data-review-apply]')).toBeInViewport({ratio:1});
  expect(await saved(request)).toEqual(before);
  await page.locator('[data-review-close]').click();
  await page.reload();await ready(page);await inspect(page);
  expect(await saved(request)).toEqual(before);
});

test('Use applies exactly the reviewed job and preserves the generated PNG',async({page,request},testInfo)=>{
  await request.post('/__test__/text-proposal');await request.post('/__test__/finish-drawing');
  const before=await saved(request),state=await (await request.get(base+'/composition/components')).json();
  const job=state.jobs.find(j=>j.component==='foglar'),writes=[];
  page.on('request',r=>{if(r.method()==='PATCH' && r.url().endsWith('/composition/components'))writes.push(r.postDataJSON());});
  await open(page,testInfo);await inspect(page);await page.locator('[data-review-apply]').click();
  await expect(page.locator('[data-composition-review]')).not.toBeVisible();
  await expect(page.locator('.composition-proposal-card')).not.toBeVisible();
  expect(writes).toEqual([{revision:state.revision,component:'foglar',job:job.id,enabled:true}]);
  const after=await saved(request);
  expect(after.layers['drawing-proposal']).toBe(true);expect(after.layers['storyboard-only']).toBe(false);
  expect(after.assets).toEqual(before.assets);expect(after.usage_created).toBe(false);
  const source=await (await request.get(base+'/render-source')).json();expect(source.image).toBe(output);
});

test('a broken image keeps Use disabled and a read-only retry displays the same proposal',async({page,request},testInfo)=>{
  await request.post('/__test__/finish-drawing');const before=await saved(request);
  let broken=true;
  await page.route('**/render-source/preview?**',async route=>{
    if(broken){broken=false;return route.fulfill({status:200,contentType:'image/webp',body:'invalid image'});}
    await route.continue();
  });
  await open(page,testInfo);await page.getByRole('button',{name:'Prohlédnout návrh',exact:true}).click();
  await expect(page.locator('[data-review-retry]')).toBeVisible();
  await expect(page.locator('[data-review-apply]')).toBeDisabled();
  await page.locator('[data-review-retry]').click();
  await expect(page.locator('[data-review-apply]')).toBeEnabled();
  expectedDrawing(await pixel(page.locator('[data-review-image]')));
  expect(await saved(request)).toEqual(before);
});

test('a completed job appears after polling without activating it or replacing the saved preview',async({page,request},testInfo)=>{
  await open(page,testInfo);await expect(page.locator('.composition-proposal-card')).not.toBeVisible();
  await request.post('/__test__/finish-drawing');const before=await saved(request);
  await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
  await expect(page.locator('.composition-proposal-card')).toBeVisible();await inspect(page);
  expect(await saved(request)).toEqual(before);
});

test('deleting the selected PNG falls back to text and keeps generation available without writing XML',async({page,request},testInfo)=>{
  await request.post('/__test__/finish-drawing');await open(page,testInfo);await inspect(page);
  await page.locator('[data-review-apply]').click();
  await expect(page.locator('[data-composition-review]')).not.toBeVisible();
  await request.post('/__test__/delete-composition-png');const before=await saved(request);
  await page.reload();await ready(page);
  await expect(page.locator('.composition-proposal-card')).not.toBeVisible();
  await expect(page.getByRole('button',{name:'Foglar (z referencí)',exact:true})).toBeEnabled();
  await expect(page.locator('.window-stage .preview-progress')).not.toBeVisible();
  const preview=await (await request.get(base+'/preview-stack?source_mode=composition')).json();
  expect(preview.passes.length).toBeGreaterThan(0);
  expect(await saved(request)).toEqual(before);
});

test('a changed page cannot approve a preview made from the older revision',async({page,request},testInfo)=>{
  await request.post('/__test__/finish-drawing');await open(page,testInfo);await inspect(page);
  const neighbor=await (await request.get('/page/12/window/1/xml')).json();
  neighbor.xml=neighbor.xml.replace('Deterministic test scene.','Concurrent edit.');
  expect((await request.put('/page/12/window/1/xml',{data:neighbor})).ok()).toBe(true);
  const before=await saved(request);
  await page.locator('[data-review-apply]').click();
  await expect(page.locator('[data-review-status]')).toContainText('Stránka se změnila');
  await expect(page.locator('[data-composition-review]')).toBeVisible();
  expect(await saved(request)).toEqual(before);
});

test('the Composition card discards only the unused draft and persists after reload',async({page,request},testInfo)=>{
  await request.post('/__test__/finish-drawing');
  const before=await saved(request),windowBefore=await (await request.get(base+'/xml')).json();
  await open(page,testInfo);
  await page.locator('.composition-proposal-card').getByRole('button',{name:'Zahodit návrh',exact:true}).click();
  await expect(page.locator('.composition-proposal-card')).not.toBeVisible();
  const after=await saved(request);
  expect(after.layers['drawing-proposal']).toBeUndefined();expect(after.layers['storyboard-only']).toBe(true);
  expect(after.assets).toEqual(before.assets);expect(after.usage_created).toBe(false);
  expect((await (await request.get(base+'/xml')).json()).xml).toBe(windowBefore.xml);
  await page.reload();await ready(page);await expect(page.locator('.composition-proposal-card')).not.toBeVisible();
});

test('the review dialog can discard its exact proposal without using it',async({page,request},testInfo)=>{
  await request.post('/__test__/finish-drawing');const before=await saved(request);
  await open(page,testInfo);await inspect(page);
  await expect(page.locator('[data-review-discard]')).toBeInViewport({ratio:1});
  await page.locator('[data-review-discard]').click();
  await expect(page.locator('[data-composition-review]')).not.toBeVisible();
  await expect(page.locator('.composition-proposal-card')).not.toBeVisible();
  expect((await saved(request)).assets).toEqual(before.assets);
  expect((await saved(request)).layers['storyboard-only']).toBe(true);
});

test('a stale review cannot discard a changed page',async({page,request},testInfo)=>{
  await request.post('/__test__/finish-drawing');await open(page,testInfo);await inspect(page);
  const neighbor=await (await request.get('/page/12/window/1/xml')).json();
  neighbor.xml=neighbor.xml.replace('Deterministic test scene.','Concurrent edit.');
  expect((await request.put('/page/12/window/1/xml',{data:neighbor})).ok()).toBe(true);
  const before=await saved(request),deletes=[];
  page.on('request',r=>{if(r.method()==='DELETE')deletes.push(r.url());});
  await page.locator('[data-review-discard]').click();
  await expect(page.locator('[data-review-status]')).toContainText('Stránka se změnila');
  await expect(page.locator('[data-composition-review]')).toBeVisible();
  expect(await saved(request)).toEqual(before);expect(deletes).toEqual([]);
});

test('failed discard keeps the card and allows retry',async({page,request},testInfo)=>{
  await request.post('/__test__/finish-drawing');const before=await saved(request);
  let fail=true;
  await page.route('**/layers/image?**',async route=>{
    if(route.request().method()==='DELETE' && fail){fail=false;return route.fulfill({status:422,contentType:'application/json',body:JSON.stringify({error:'Zahození se nezdařilo.'})});}
    await route.continue();
  });
  await open(page,testInfo);
  const discard=page.locator('.composition-proposal-card').getByRole('button',{name:'Zahodit návrh',exact:true});
  await discard.click();await expect(page.locator('[data-component-status]')).toContainText('Zahození se nezdařilo.');
  expect(await saved(request)).toEqual(before);await expect(discard).toBeEnabled();
  await discard.click();await expect(page.locator('.composition-proposal-card')).not.toBeVisible();
});
