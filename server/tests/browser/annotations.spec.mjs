import {test,expect} from '@playwright/test';

const base='/page/12/window/1/annotations';
async function ready(page) { await expect(page.locator('.window-reader')).not.toHaveAttribute('inert',''); }
async function saved(request) { return (await request.get('/__test__/state')).json(); }
async function draw(page,touch) {
  const [a,b]=await page.locator('.marker-canvas svg').evaluate(svg=>{
    const matrix=svg.getScreenCTM();
    return [[40,50],[60,50]].map(([x,y])=>{
      const p=new DOMPoint(x,y).matrixTransform(matrix);return {x:p.x,y:p.y};
    });
  });
  if(touch) {
    const session=await page.context().newCDPSession(page);
    await session.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[a]});
    await session.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[b]});
    await session.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
    await session.detach();
  } else {
    await page.mouse.move(a.x,a.y);await page.mouse.down();
    await page.mouse.move(b.x,b.y,{steps:4});await page.mouse.up();
  }
}

test.beforeEach(async({request})=>{await request.post('/__test__/reset');});

test('Layers Marker draws and saves the visible layers without changing XML or artwork',async({page,request},testInfo)=>{
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/1/layers?style=foglar`);await ready(page);
  // Visibility is persisted independently before Marker opens. Wait for each
  // save, then measure Marker's read-only behavior against that saved state.
  await Promise.all([
    page.waitForResponse(response=>response.url().endsWith('/visibility') && response.request().method()==='PATCH'),
    page.locator('[data-layers-lazura-python-visible]').uncheck()
  ]);
  await Promise.all([
    page.waitForResponse(response=>response.url().endsWith('/visibility') && response.request().method()==='PATCH'),
    page.getByRole('checkbox',{name:'Zobrazit vrstvu P12W1-bedroom',exact:true}).uncheck()
  ]);
  await expect(page.locator('[data-layers-lazura-python-visible]')).toBeEnabled();
  const before=await saved(request);
  await expect(page.getByRole('button',{name:'✎ Marker',exact:true})).toBeInViewport({ratio:1});
  await page.getByRole('button',{name:'✎ Marker',exact:true}).click();
  await expect(page.locator('.marker-ready')).toBeVisible();
  const pixel=await page.locator('.marker-canvas image').evaluate(async image=>{
    const bitmap=new Image();bitmap.src=image.getAttribute('href');await bitmap.decode();
    const canvas=document.createElement('canvas');canvas.width=bitmap.naturalWidth;canvas.height=bitmap.naturalHeight;
    const context=canvas.getContext('2d');context.drawImage(bitmap,0,0);
    return [...context.getImageData(50,50,1,1).data];
  });
  expect(pixel).toEqual([255,255,255,255]);
  await draw(page,testInfo.project.use.hasTouch);
  await expect(page.locator('[data-marker-strokes] polyline')).toHaveCount(1);
  await page.locator('[data-marker-note]').fill('Opravit pouze označenou skálu.');
  await page.locator('[data-marker-save]').click();
  await expect(page.locator('[data-marker-status]')).toContainText('Označení uloženo');
  const state=await (await request.get(base)).json();
  expect(state.stale).toBe(false);
  expect(state.annotation.note).toBe('Opravit pouze označenou skálu.');
  expect(state.annotation.view.source_mode).toBe('layers');
  expect(state.annotation.view.visibility.bedroom).toBe(false);
  expect(state.annotation.view.visibility['lazura-python-layers']).toBe(false);
  expect(state.annotation.strokes[0].points[0]).toEqual([40,50]);
  expect(state.annotation.strokes[0].points.at(-1)).toEqual([60,50]);
  expect(await saved(request)).toEqual(before);
  await page.locator('[data-marker-close]').click();
  await page.locator('[data-marker-open]').click();
  await expect(page.locator('.marker-ready')).toBeVisible();
  await expect(page.locator('[data-marker-strokes] polyline')).toHaveCount(1);
  await expect(page.locator('[data-marker-note]')).toHaveValue('Opravit pouze označenou skálu.');
  await expect(page.locator('[data-marker-save]')).toBeDisabled();
});

test('layer drafts block Marker until reset, and Composition still saves annotations',async({page,request},testInfo)=>{
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/1/layers`);await ready(page);
  const before=await saved(request);
  await page.getByRole('button',{name:'Upravit vrstvu P12W1-bedroom',exact:true}).click();
  await page.locator('#layer-x').fill('1');
  await expect(page.locator('[data-marker-open]')).toBeDisabled();
  await expect(page.locator('[data-marker-open]')).toHaveAttribute('title','Nejdřív ulož nebo zruš změny vrstev.');
  await page.locator('[data-tools-close]').click();
  await page.locator('[data-layer-draft-reset]').click();
  await expect(page.locator('[data-marker-open]')).toBeEnabled();
  expect(await saved(request)).toEqual(before);
  await page.goto(`/${profile}/page/12/window/1/composition`);await ready(page);
  const composition=await saved(request);
  await page.locator('[data-marker-open]').click();
  await expect(page.locator('.marker-ready')).toBeVisible();
  await page.locator('[data-marker-note]').fill('Poznámka z Composition.');
  await page.locator('[data-marker-save]').click();
  await expect(page.locator('[data-marker-status]')).toContainText('Označení uloženo');
  expect((await (await request.get(base)).json()).annotation.view.source_mode).toBe('composition');
  expect(await saved(request)).toEqual(composition);
});
