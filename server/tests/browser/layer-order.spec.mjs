import {test,expect} from '@playwright/test';

async function cards(page){
  return page.locator('.layer-track > [data-layer-key]:visible').evaluateAll(items=>items.map(item=>item.dataset.layerKey));
}
async function ready(page){await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');}

test('wash cards follow XML paint order while disabled, moved, reset, saved and reloaded',async({page,request},testInfo)=>{
  await request.post('/__test__/reset');await request.post('/__test__/interleaved-washes');
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/1/layers`);await ready(page);
  const initial=['bedroom','lazura-ai-layers','window-glass','window','eli','composition','lazura-python-layers'];
  await expect.poll(()=>cards(page)).toEqual(initial);
  const ai=page.locator('[data-layers-lazura-visible]');await expect(ai).not.toBeChecked();
  // Move the drawing above the pigment in a placement draft, then cancel it.
  await page.getByRole('button',{name:'Upravit vrstvu Postava',exact:true}).click();
  await page.getByRole('button',{name:'Dopředu →',exact:true}).click();
  await page.getByRole('button',{name:'Dopředu →',exact:true}).click(); // also cross the disabled composition slot
  const moved=['bedroom','lazura-ai-layers','window-glass','window','composition','lazura-python-layers','eli'];
  await expect.poll(()=>cards(page)).toEqual(moved);
  await page.locator('[data-layer-reset]').click();await expect.poll(()=>cards(page)).toEqual(initial);
  await page.getByRole('button',{name:'Dopředu →',exact:true}).click();
  await page.getByRole('button',{name:'Dopředu →',exact:true}).click();
  await expect(page.locator('[data-layer-save]')).toBeEnabled();await page.locator('[data-layer-save]').click();
  await expect(page.locator('.layer-draft-actions')).toBeHidden();
  await page.reload();await ready(page);await expect.poll(()=>cards(page)).toEqual(moved);
  // Visibility changes cannot move a disabled wash back to the start of the strip.
  await ai.check();await expect(ai).toBeEnabled();await expect.poll(()=>cards(page)).toEqual(moved);
  const state=await(await request.get('/__test__/state')).json();expect(state.usage_created).toBe(false);
});

test('new artistic types join the XML stack after worker completion and type switching',async({page,request},testInfo)=>{
  await request.post('/__test__/reset');
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}/page/12/window/1/layers`);await ready(page);
  const objects=['bedroom','window-glass','window','eli','composition'];
  await expect.poll(()=>cards(page)).toEqual([...objects,'lazura-ai-layers','lazura-python-layers']);
  await request.post('/__test__/finish-splattered');
  const type=page.getByRole('combobox',{name:'Typ lazury',exact:true});await type.selectOption('splattered');
  await expect(type).toBeEnabled();
  const layers=await(await request.get('/page/12/window/1/layers')).json();
  const bound=await(await request.get('/page/12/window/1/composition/components?source_mode=layers&wash_type=splattered')).json();
  const washKeys=[bound.lazura,bound.python,...bound.other_washes].flatMap(value=>value.keys);
  const expected=layers.layers.filter(layer=>layer.artwork &&
    ((!layer.lazura && /^(03_composition|04_objects|05_masks)\//.test(layer.image)) || washKeys.includes(layer.key))).map(layer=>layer.key);
  await expect.poll(()=>cards(page)).toEqual(expected);
  await type.selectOption('soft');await expect(type).toBeEnabled();
  await expect.poll(()=>cards(page)).toEqual(expected);
  await page.reload();await ready(page);await expect.poll(()=>cards(page)).toEqual(expected);
  expect((await(await request.get('/__test__/state')).json()).usage_created).toBe(false);
});
