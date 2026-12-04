import {test,expect} from '@playwright/test';

async function saved(request) { return (await request.get('/__test__/state')).json(); }
async function pixel(page) {
  return page.locator('.sheet image').evaluate(async image=>{
    const bitmap=new Image();bitmap.src=image.getAttribute('href');await bitmap.decode();
    const canvas=document.createElement('canvas');canvas.width=bitmap.naturalWidth;canvas.height=bitmap.naturalHeight;
    const context=canvas.getContext('2d');context.drawImage(bitmap,0,0);
    return context.getImageData(Math.floor(canvas.width*.75),Math.floor(canvas.height*.75),1,1).data[0];
  });
}
async function slide(page,value) {
  await page.locator('#layer-brightness').evaluate((input,value)=>{
    input.value=String(value);input.dispatchEvent(new Event('input',{bubbles:true}));
  },value);
}
async function openBrightness(page,key) {
  await page.locator('.reader-details > summary').click();
  await page.locator('#layer-picker').selectOption(key);
  await page.locator('[data-layer-brightness-open]').click();
}

test.beforeEach(async({page,request},testInfo)=>{
  await request.post('/__test__/reset');
  page.on('request',request=>{
    if(request.method()==='POST' && /\/(composition\/components|lazura|composition|object)$/.test(new URL(request.url()).pathname))
      throw new Error('Brightness controls must never generate images.');
  });
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/1/layers?style=foglar`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  const overflow=await page.locator('.layer-card-actions').evaluateAll(groups=>groups.some(group=>
    [...group.children].some(button=>button.getBoundingClientRect().right>group.getBoundingClientRect().right+1)));
  expect(overflow).toBe(false);
  await expect(page.locator('.layer-track .layer-brightness')).toHaveCount(0);
});

test('brightness changes proof live, preserves washes and source PNGs, and saves only on request',async({page,request})=>{
  const before=await saved(request), original=await pixel(page);
  await openBrightness(page,'bedroom');
  const panel=page.getByRole('dialog',{name:'Světlost vrstvy',exact:true});
  await expect(panel).toBeVisible();
  await expect(page.locator('.reader-details')).not.toHaveAttribute('open','');
  await expect(page.getByRole('slider',{name:/Světlost/})).toBeFocused();
  // Keyboard input is usable, including on the phone layout.
  await page.getByRole('slider',{name:/Světlost/}).press('ArrowLeft');
  await expect(page.locator('[data-layer-brightness-value]')).toHaveText('-1 %');
  await slide(page,-50);
  await expect.poll(()=>pixel(page)).toBeLessThan(original-60);
  expect(await saved(request)).toEqual(before);
  await expect(page.locator('#layer-brightness')).toBeEnabled();
  await expect(page.locator('[data-layer-brightness-save]')).toBeEnabled();
  await page.locator('[data-layer-brightness-save]').click();
  await expect(page.locator('.layer-draft-actions')).toBeHidden();
  expect((await saved(request)).brightness.bedroom).toBe(-.5);
  expect((await saved(request)).assets).toEqual(before.assets);
  expect((await saved(request)).layers).toEqual(before.layers);
  expect((await saved(request)).usage_created).toBe(false);
  // The existing Python wash remains registered: 50% drawing × its original wash.
  expect(await pixel(page)).toBeGreaterThan(70);
  expect(await pixel(page)).toBeLessThan(110);
  await page.locator('[data-layer-brightness-close]').click();
  await page.reload();await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await openBrightness(page,'bedroom');
  await expect(page.locator('#layer-brightness')).toHaveValue('-50');
  await page.locator('[data-layer-brightness-neutral]').click();
  await expect.poll(()=>pixel(page)).toBeGreaterThan(original-3);
  // A reset is also a draft until saved.
  expect((await saved(request)).brightness.bedroom).toBe(-.5);
  await expect(page.locator('[data-layer-brightness-save]')).toBeEnabled();
  await page.locator('[data-layer-brightness-save]').click();
  await expect.poll(async()=>(await saved(request)).brightness.bedroom).toBe(0);
});

test('rapid input keeps slider enabled during rendering and only latest draft reaches proof',async({page,request})=>{
  const before=await saved(request), original=await pixel(page);
  await openBrightness(page,'lazura-python-layers');
  await expect(page.locator('#layer-brightness-picker')).toHaveValue('lazura-python-layers');
  let release;
  const hold=new Promise(resolve=>{release=resolve;});
  let first=true;
  await page.route('**/layers/preview?**',async route=>{
    if(first){first=false;await hold;}
    await route.continue();
  });
  const pending=page.waitForRequest('**/layers/preview?**');
  await slide(page,20);await pending;
  await expect(page.locator('#layer-brightness')).toBeEnabled();
  await slide(page,80);await slide(page,50);release();
  await expect.poll(()=>pixel(page)).toBeGreaterThan(original+30);
  await expect(page.locator('[data-layer-brightness-save]')).toBeEnabled();
  await expect(page.locator('#layer-brightness')).toHaveValue('50');
  await expect(page.locator('[data-layer-brightness-value]')).toHaveText('+50 %');
  await page.locator('[data-layer-brightness-close]').click();
  await page.locator('[data-layer-draft-reset]').click();
  await expect.poll(()=>pixel(page)).toBeLessThan(original+3);
  expect(await saved(request)).toEqual(before);
});
