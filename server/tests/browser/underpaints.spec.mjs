import {test,expect} from '@playwright/test';

async function saved(request) { return (await request.get('/__test__/state')).json(); }
async function center(page) {
  return page.locator('.sheet image').evaluate(async image=>{
    const bitmap=new Image();bitmap.src=image.getAttribute('href');await bitmap.decode();
    const canvas=document.createElement('canvas');canvas.width=bitmap.naturalWidth;canvas.height=bitmap.naturalHeight;
    const context=canvas.getContext('2d');context.drawImage(bitmap,0,0);
    return context.getImageData(Math.floor(canvas.width/2),Math.floor(canvas.height/2),1,1).data[0];
  });
}

test('underpaints have their own visible controls and hiding Eli leaves no hidden white silhouette',async({page,request},testInfo)=>{
  await request.post('/__test__/reset');await request.post('/__test__/underpaints');
  const before=await saved(request);
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/1/layers`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  const mask=page.getByRole('checkbox',{name:'Zobrazit vrstvu eli – podmalba',exact:true});
  const roomMask=page.getByRole('checkbox',{name:'Zobrazit vrstvu kitchen – podmalba',exact:true});
  await expect(mask).toBeEnabled();await expect(roomMask).toBeEnabled();
  await expect(mask).toBeChecked();await expect(roomMask).toBeChecked();
  await expect(page.locator('.layer-mask')).toHaveCount(2);
  expect(await page.locator('.layer-mask > .layer-thumbnail').evaluateAll(buttons=>
    buttons.every(button=>getComputedStyle(button).backgroundImage!=='none'))).toBe(true);
  await page.getByRole('checkbox',{name:'Zobrazit vrstvu P12W1-eli',exact:true}).uncheck();
  await expect.poll(()=>center(page)).toBeGreaterThan(250);
  await mask.uncheck();await expect.poll(()=>center(page)).toBeLessThan(5);
  await expect(roomMask).toBeChecked();
  await roomMask.uncheck();await expect(roomMask).toBeEnabled();expect((await saved(request)).assets).toEqual(before.assets);
  await expect(page.locator('.layer-draft-actions')).toBeHidden();
  await page.reload();await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await expect(mask).not.toBeChecked();await expect(roomMask).not.toBeChecked();
  expect((await saved(request)).usage_created).toBe(false);
});
