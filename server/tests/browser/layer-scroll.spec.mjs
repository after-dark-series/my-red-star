import {test,expect} from '@playwright/test';

for(const height of [720,520])test(`desktop layers remain reachable from the first row after reordering washes at height ${height}`,async({page,request},testInfo)=>{
  test.skip(testInfo.project.name!=='desktop','Vertical desktop grid.');
  await page.setViewportSize({width:1280,height});
  await request.post('/__test__/reset');
  await request.post('/__test__/underpaints');
  await request.post('/__test__/legacy-washes');
  const before=await(await request.get('/__test__/state')).json();
  await page.goto('/mac/page/12/window/1/layers');
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  const track=page.locator('.layer-track');
  const first=page.getByRole('button',{name:'Zvětšit vrstvu P12W1-bedroom',exact:true});
  await expect.poll(()=>track.evaluate(el=>el.scrollTop)).toBeLessThanOrEqual(1);
  await expect(first).toBeInViewport({ratio:1});
  const more=page.getByRole('button',{name:'Další vrstvy ↓',exact:true});
  await expect(more).toBeEnabled();await more.click();
  await expect.poll(()=>track.evaluate(el=>el.scrollTop)).toBeGreaterThan(100);
  const box=await track.boundingBox();
  // Use the edge so a thumbnail's hover preview cannot intercept the wheel.
  await page.mouse.move(box.x+box.width-2,box.y+box.height/2);
  await page.mouse.wheel(0,4000);
  await expect.poll(()=>track.evaluate(el=>el.scrollTop)).toBeGreaterThan(200);
  await expect(more).toBeDisabled();
  const bottom=await track.evaluate(el=>el.scrollTop);
  await page.mouse.wheel(0,-50);
  await expect.poll(()=>track.evaluate(el=>el.scrollTop)).toBeLessThan(bottom-15);
  await page.mouse.wheel(0,-4000);
  await expect.poll(()=>track.evaluate(el=>el.scrollTop)).toBeLessThanOrEqual(1);
  await expect(first).toBeInViewport({ratio:1});
  await page.reload();await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await expect.poll(()=>track.evaluate(el=>el.scrollTop)).toBeLessThanOrEqual(1);
  await expect(first).toBeInViewport({ratio:1});
  expect(await(await request.get('/__test__/state')).json()).toEqual(before);
});
