import {test,expect} from '@playwright/test';

async function saved(request){return (await request.get('/__test__/state')).json();}
async function pixel(page){
  return page.locator('.sheet image').evaluate(async image=>{
    const bitmap=new Image();bitmap.src=image.getAttribute('href');await bitmap.decode();
    const canvas=document.createElement('canvas');canvas.width=bitmap.naturalWidth;canvas.height=bitmap.naturalHeight;
    const context=canvas.getContext('2d');context.drawImage(bitmap,0,0);
    return context.getImageData(Math.floor(canvas.width*.25),Math.floor(canvas.height*.5),1,1).data[0];
  });
}

test('Astrid stored as a scene PNG remains a visible editable layer beside fluff',async({page,request},testInfo)=>{
  await request.post('/__test__/reset');await request.post('/__test__/mixed-scene-layers');
  const before=await saved(request),profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/4/layers?style=storyboard`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  const astrid=page.getByRole('checkbox',{name:'Zobrazit vrstvu Astrid',exact:true});
  await expect(astrid).toBeEnabled();await expect(astrid).toBeChecked();
  await expect(page.getByRole('checkbox',{name:'Zobrazit vrstvu P12W4-fluff',exact:true})).toBeChecked();
  expect(await pixel(page)).toBe(180);expect(await saved(request)).toEqual(before);
  await astrid.uncheck();await expect(astrid).toBeEnabled();
  await expect.poll(()=>pixel(page)).toBe(255);
  await page.reload();await expect(astrid).toBeEnabled();await expect(astrid).not.toBeChecked();
  expect(await pixel(page)).toBe(255);
  await astrid.check();await expect(astrid).toBeEnabled();await expect.poll(()=>pixel(page)).toBe(180);
  await page.getByRole('button',{name:'Upravit vrstvu Astrid',exact:true}).click();
  await expect(page.locator('#layer-picker')).toHaveValue('storyboard-only');
  await expect(page.locator('#layer-x')).toHaveValue('100');
  const after=await saved(request);expect(after.assets).toEqual(before.assets);expect(after.usage_created).toBe(false);
});
