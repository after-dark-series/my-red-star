import {test,expect} from '@playwright/test';

async function saved(request){return (await request.get('/__test__/state')).json();}
async function pixel(page){
  return page.locator('.sheet image').evaluate(async image=>{
    const bitmap=new Image();bitmap.src=image.getAttribute('href');await bitmap.decode();
    const canvas=document.createElement('canvas');canvas.width=bitmap.naturalWidth;canvas.height=bitmap.naturalHeight;
    const context=canvas.getContext('2d');context.drawImage(bitmap,0,0);
    return context.getImageData(Math.floor(canvas.width*.75),Math.floor(canvas.height*.75),1,1).data[0];
  });
}

test.beforeEach(async({request,page},testInfo)=>{
  await request.post('/__test__/reset');await request.post('/__test__/legacy-washes');
  page.on('request',request=>{
    if(request.method()==='POST' && /\/(composition\/components|lazura|composition|object)$/.test(new URL(request.url()).pathname))
      throw new Error('Legacy visibility must not generate images.');
  });
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/1/layers?style=storyboard`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
});

test('legacy pigment remains visible in the controls for both artistic types and can be turned off persistently',async({page,request})=>{
  const before=await saved(request);
  const group=page.locator('[data-layer-group="Lazura Python 2"]');
  const toggle=group.getByRole('checkbox',{name:'Zobrazit skupinu Lazura Python 2',exact:true});
  await expect(toggle).toBeEnabled();await expect(toggle).toBeChecked();
  for(const input of await page.getByRole('checkbox',{name:/^Zobrazit vrstvu P12W1-/}).all())await expect(input).not.toBeChecked();
  expect(await pixel(page)).toBeLessThan(200);
  const type=page.getByRole('combobox',{name:'Typ lazury',exact:true});
  await type.selectOption('splattered');await expect(type).toBeEnabled();
  await expect(toggle).toBeVisible();await expect(toggle).toBeChecked();
  const writes=[];page.on('request',r=>{if(r.method()==='PATCH' && r.url().endsWith('/visibility'))writes.push(r.postDataJSON());});
  await toggle.uncheck();await expect(toggle).toBeEnabled();
  expect(writes).toHaveLength(1);expect(writes[0].visibility).toEqual({'legacy-0':false,'legacy-1':false});
  expect(await pixel(page)).toBe(255);
  await expect(page.locator('.layer-draft-actions')).toBeHidden();
  await page.reload();await expect(toggle).toBeEnabled();await expect(toggle).not.toBeChecked();
  await expect(type).toHaveValue('splattered');expect(await pixel(page)).toBe(255);
  const after=await saved(request);
  expect(after.layers['legacy-0']).toBe(false);expect(after.layers['legacy-1']).toBe(false);
  expect(after.assets).toEqual(before.assets);expect(after.usage_created).toBe(false);
  await toggle.check();await expect(toggle).toBeEnabled();expect(await pixel(page)).toBeLessThan(200);
});

test('legacy sublayers have independent controls and a mixed group survives reload',async({page,request})=>{
  const group=page.locator('[data-layer-group="Lazura Python 2"]');
  await group.locator('summary').click();
  const shirt=group.getByRole('checkbox',{name:'Zobrazit vrstvu Košile',exact:true});
  const shadow=group.getByRole('checkbox',{name:'Zobrazit vrstvu Stíny',exact:true});
  await expect(shirt).toBeChecked();await expect(shadow).toBeChecked();
  const previous=await pixel(page);await shadow.uncheck();await expect(shadow).toBeEnabled();
  expect(await pixel(page)).toBeGreaterThan(previous+30);
  const toggle=group.getByRole('checkbox',{name:'Zobrazit skupinu Lazura Python 2',exact:true});
  expect(await toggle.evaluate(input=>input.indeterminate)).toBe(true);
  await page.reload();await expect(toggle).toBeEnabled();
  expect(await toggle.evaluate(input=>input.indeterminate)).toBe(true);
  await group.locator('summary').click();await expect(shirt).toBeChecked();await expect(shadow).not.toBeChecked();
  expect((await saved(request)).usage_created).toBe(false);
});

test('original AI and Python 2 remain switchable when all content is off and Python 1 is absent',async({page,request})=>{
  const ai=page.getByRole('checkbox',{name:'Zobrazit vrstvu Lazura AI – původní',exact:true});
  const python=page.getByRole('checkbox',{name:'Zobrazit skupinu Lazura Python 2',exact:true});
  await expect(ai).toBeEnabled();await expect(ai).not.toBeChecked();
  await expect(page.getByRole('checkbox',{name:/Lazura Python 1/})).toHaveCount(0);
  await python.uncheck();await expect(python).toBeEnabled();
  expect(await pixel(page)).toBe(255);
  const before=await saved(request);
  await ai.check();await expect(ai).toBeEnabled();expect(await pixel(page)).toBeLessThan(200);
  await page.reload();await expect(ai).toBeEnabled();await expect(ai).toBeChecked();
  await expect(python).toBeVisible();await expect(python).not.toBeChecked();
  expect((await saved(request)).layers['legacy-ai']).toBe(true);
  await ai.uncheck();await expect(ai).toBeEnabled();
  await python.check();await expect(python).toBeEnabled();
  await page.reload();await expect(python).toBeEnabled();await expect(python).toBeChecked();
  await expect(ai).not.toBeChecked();expect(await pixel(page)).toBeLessThan(200);
  const after=await saved(request);
  expect(after.layers['legacy-ai']).toBe(false);
  expect(after.layers['legacy-0']).toBe(true);expect(after.layers['legacy-1']).toBe(true);
  expect(after.assets).toEqual(before.assets);expect(after.usage_created).toBe(false);
});
