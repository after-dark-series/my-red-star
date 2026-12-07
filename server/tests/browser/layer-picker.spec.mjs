import {test,expect} from '@playwright/test';

test('tool pickers prefer enabled layers while keeping inactive alternatives selectable',async({page,request},testInfo)=>{
  await request.post('/__test__/reset');
  await request.post('/__test__/legacy-washes');
  const before=await(await request.get('/__test__/state')).json();
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/1/layers?style=foglar`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await page.locator('.reader-details > summary').click();
  const picker=page.locator('#layer-picker'), brightness=page.locator('#layer-brightness-picker');
  await expect(picker).toHaveValue('legacy-0');
  await expect(brightness).toHaveValue('legacy-0');
  for(const select of [picker,brightness]) {
    const options=await select.locator('option').evaluateAll(nodes=>nodes.map(node=>({key:node.value,label:node.textContent})));
    expect(options.slice(0,2).map(option=>option.key)).toEqual(['legacy-0','legacy-1']);
    expect(options.slice(2).every(option=>option.label.endsWith(' · vypnuto'))).toBe(true);
    expect(options.find(option=>option.key==='bedroom').label).toMatch(/^1\. /);
  }
  await picker.selectOption('bedroom');
  await page.locator('[data-layer-brightness-open]').click();
  await expect(brightness).toHaveValue('bedroom');
  await brightness.selectOption('legacy-1');
  await expect(picker).toHaveValue('legacy-1');
  expect(await(await request.get('/__test__/state')).json()).toEqual(before);
});
