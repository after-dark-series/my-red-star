import {test,expect} from '@playwright/test';

async function red(page,selector) {
  await page.locator(selector).first().scrollIntoViewIfNeeded();
  await expect.poll(()=>page.locator(selector).first().evaluate(async element=>{
    const source=element.getAttribute('href') || element.getAttribute('src');
    if (!source) return false;
    const image=new Image();image.src=source;await image.decode();
    const canvas=document.createElement('canvas');canvas.width=image.naturalWidth;canvas.height=image.naturalHeight;
    const context=canvas.getContext('2d');context.drawImage(image,0,0);
    const [r,,b]=context.getImageData(Math.floor(canvas.width*.1),Math.floor(canvas.height*.1),1,1).data;
    return r>200 && b<60;
  })).toBe(true);
}

test('retired cookies cannot switch reader/editor artwork or expose body controls',async({page,request},testInfo)=>{
  await request.post('/__test__/reset');
  await request.post('/__test__/ordinary-daniel');
  const before=await (await request.get('/__test__/state')).json();
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  for (const value of ['fat','middle']) {
    await page.context().addCookies([{name:'daniel_body',value,url:'http://127.0.0.1:8880'}]);
    await page.goto(`/${profile}/page/12`);
    await expect(page.locator('[data-daniel-body],.daniel-variants')).toHaveCount(0);
    await expect(page.locator('script[src*="daniel-variants"]')).toHaveCount(0);
    await red(page,'[data-page-image]');
    await page.goto(`/${profile}/page/12/window/1/layers?style=foglar`);
    await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
    await red(page,'.sheet image');
    await red(page,'.layer-card[data-layer-key="bedroom"] img');
  }
  expect(await (await request.get('/__test__/state')).json()).toEqual(before);
});
