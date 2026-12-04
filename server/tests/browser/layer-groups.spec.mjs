import {test,expect} from '@playwright/test';

async function saved(request) { return (await request.get('/__test__/state')).json(); }

test('one background card controls two apertures while each remains independently editable',async({page,request},testInfo)=>{
  await request.post('/__test__/reset');await request.post('/__test__/group-layers');
  const before=await saved(request);
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/1/layers`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  const group=page.locator('[data-layer-group="Pozadí"]');
  await expect(group).toHaveCount(1);
  await expect(group.locator(':scope > .layer-thumbnail')).toHaveCount(1);
  await expect(group.getByRole('button',{name:'Zvětšit vrstvu Okno'})).toBeHidden();
  const toggle=group.getByRole('checkbox',{name:'Zobrazit skupinu Pozadí',exact:true});
  await expect(toggle).toBeEnabled();await expect(toggle).toBeChecked();
  await toggle.uncheck();await expect(toggle).toBeEnabled();
  await group.locator('summary').click();
  const window=group.getByRole('checkbox',{name:'Zobrazit vrstvu Okno',exact:true});
  const door=group.getByRole('checkbox',{name:'Zobrazit vrstvu Dveře',exact:true});
  await expect(window).not.toBeChecked();await expect(door).not.toBeChecked();
  expect((await saved(request)).assets).toEqual(before.assets);
  await toggle.check();await expect(toggle).toBeEnabled();await expect(window).toBeChecked();await expect(door).toBeChecked();
  await door.uncheck();await expect(door).toBeEnabled();
  expect(await toggle.evaluate(input=>input.indeterminate)).toBe(true);
  await expect(window).toBeChecked();expect((await saved(request)).assets).toEqual(before.assets);
  await page.reload();await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  expect(await toggle.evaluate(input=>input.indeterminate)).toBe(true);
  await group.locator('summary').click();
  await group.getByRole('button',{name:'Upravit vrstvu Dveře',exact:true}).click();
  await expect(page.locator('#layer-picker')).toHaveValue('bedroom-door');
  await expect(page.locator('#layer-picker option:checked')).toContainText('Pozadí / Dveře');
  await page.locator('#layer-x').fill('15');
  await expect(page.locator('[data-layer-save]')).toBeEnabled();await page.locator('[data-layer-save]').click();
  await expect.poll(async()=>(await saved(request)).positions['bedroom-door']).toBe(15);
  expect((await saved(request)).positions.bedroom).toBe(0);
  expect((await saved(request)).assets).toEqual(before.assets);
  expect((await saved(request)).usage_created).toBe(false);
  await page.reload();await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await expect(group).toHaveCount(1);await group.locator('summary').click();
  await expect(group.getByRole('checkbox',{name:'Zobrazit vrstvu Dveře',exact:true})).not.toBeChecked();
});
