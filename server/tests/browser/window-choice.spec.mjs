import {test,expect} from '@playwright/test';

async function saved(request){return (await request.get('/__test__/state')).json();}
const ready=page=>expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');

test.beforeEach(async({page,request})=>{
  await request.post('/__test__/reset');
  page.on('request',request=>{
    if(request.method()==='POST' && /\/(composition\/components|lazura|composition|object)$/.test(new URL(request.url()).pathname))
      throw new Error('Mode selection must never generate images.');
  });
});

test('page opens the parent chooser and last selected mode controls the saved page',async({page,request},testInfo)=>{
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  const before=await saved(request),writes=[];
  page.on('request',r=>{if(r.method()==='PATCH' && r.url().endsWith('/render-source'))writes.push(r.postDataJSON());});
  await page.goto(`/${profile}/page/12`);
  await page.getByRole('link',{name:'Otevřít okno 1',exact:true}).click();
  await expect(page).toHaveURL(/\/window\/1$/);
  await expect(page.getByRole('navigation',{name:'Vybrat pracovní režim'})).toBeVisible();
  await expect(page.getByRole('link',{name:'Foglar Vrstvy · Foglar',exact:true})).toHaveAttribute('href',`/${profile}/page/12/window/1/foglar`);
  await expect(page.locator('[data-source-mode="composition"]')).toHaveCount(1);
  expect(await saved(request)).toEqual(before);
  await expect(page.locator('.window-reader')).toHaveCount(0);
  await page.getByRole('link',{name:/^Foglar/}).click();await ready(page);
  await expect(page).toHaveURL(/\/window\/1\/foglar$/);
  await expect(page.getByRole('link',{name:'Vybrat režim okna',exact:true})).toBeInViewport({ratio:1});
  await expect(page.locator('.workspace-tabs')).toHaveCount(0);
  await expect(page.locator('.layer-track .layer-brightness')).toHaveCount(0);
  await expect(page.locator('[data-layers-lazura-status]')).toBeHidden();
  await expect(page.locator('[data-layers-lazura-python-note]')).toHaveCount(0);
  expect((await page.locator('[data-layers-lazura-url]').boundingBox()).height).toBeLessThanOrEqual(70);
  expect(writes).toEqual([]);expect(await saved(request)).toEqual(before);
  await page.getByRole('link',{name:'Vybrat režim okna',exact:true}).click();
  expect(await saved(request)).toEqual(before);
  await page.getByRole('link',{name:/^Composition/}).click();await ready(page);
  expect(writes).toHaveLength(1);expect(writes[0].mode).toBe('composition');
  const switched=await saved(request);
  expect(switched.layers.composition).toBe(true);expect(switched.layers.bedroom).toBe(false);
  expect(switched.assets).toEqual(before.assets);expect(switched.usage_created).toBe(false);
  await page.reload();await ready(page);expect(await saved(request)).toEqual(switched);
  await page.getByRole('link',{name:'Zpět na Stránka 12',exact:true}).click();
  await page.getByRole('link',{name:'Otevřít okno 1',exact:true}).click();
  await expect(page.getByRole('link',{name:'Composition Naposledy použito',exact:true})).toBeVisible();
  expect(await saved(request)).toEqual(switched);
  await page.getByRole('link',{name:/^Foglar/}).click();await ready(page);
  expect(writes).toHaveLength(2);
  const restored=await saved(request);
  expect(restored.layers.bedroom).toBe(true);expect(restored.layers.composition).toBe(false);
});

test('unsaved layer edits block returning to the mode chooser',async({page,request},testInfo)=>{
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/1/layers`);await ready(page);
  const before=await saved(request);
  await page.getByRole('button',{name:'Upravit vrstvu P12W1-bedroom',exact:true}).click();
  await page.locator('#layer-x').fill('1');
  await expect(page.locator('[data-layer-save]')).toBeEnabled();
  await page.locator('[data-tools-close]').click();
  await page.getByRole('link',{name:'Vybrat režim okna',exact:true}).click();
  await expect(page).toHaveURL(/\/layers$/);
  await expect(page.locator('.carousel-status')).toBeVisible();
  await expect(page.locator('.carousel-status')).toContainText('ulož nebo zruš');
  expect(await saved(request)).toEqual(before);
  await page.locator('[data-layer-draft-reset]').click();
  await expect(page.locator('.layer-draft-actions')).toBeHidden();
});

test('mode selection shows conflicts and permits retry without changing source files',async({page,request},testInfo)=>{
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/1`);
  const before=await saved(request);let reject=true;
  await page.route('**/render-source',async route=>{
    if(route.request().method()==='PATCH' && reject){reject=false;return route.fulfill({status:409,json:{error:{message:'Stránka se mezitím změnila.'}}});}
    await route.continue();
  });
  await page.getByRole('link',{name:/^Composition/}).click();
  await expect(page.locator('[data-source-status]')).toBeVisible();
  await expect(page.locator('[data-source-status]')).toHaveText('Stránka se mezitím změnila.');
  await expect(page.locator('[data-source-choice-url]')).not.toHaveAttribute('inert','');
  expect(await saved(request)).toEqual(before);
  await page.getByRole('link',{name:/^Composition/}).click();await ready(page);
  expect((await saved(request)).layers.composition).toBe(true);
  expect((await saved(request)).assets).toEqual(before.assets);
});
