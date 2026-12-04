import {test,expect} from '@playwright/test';

async function saved(request){return (await(await request.get('/__test__/state')).json());}
async function open(page,testInfo){
  await page.goto(`/${testInfo.project.use.isMobile ? 'iphone' : 'mac'}/page/12/window/1/layers`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
}

test('a failed splattered job stays explicit across type changes and reload without a false result',async({page,request},testInfo)=>{
  await request.post('/__test__/reset');await request.post('/__test__/failed-splattered');
  const before=await saved(request),writes=[];
  page.on('request',r=>{if(['POST','PATCH','DELETE'].includes(r.method()))writes.push(r.url());});
  await open(page,testInfo);
  const type=page.getByRole('combobox',{name:'Typ lazury',exact:true});
  await expect(type).toHaveValue('soft');
  const status=page.locator('[data-layers-lazura-status]');
  await expect(status).toBeVisible();await expect(status).toHaveClass(/error/);
  await expect(status).toContainText('Rozprskaná · OpenAI: Generování lazury selhalo.');
  await expect(page.getByRole('button',{name:'Ukázat výsledek',exact:true})).toBeHidden();
  for(const value of ['splattered','soft']){
    await type.selectOption(value);await expect(type).toBeEnabled();
    await expect(status).toContainText('OpenAI je dočasně přetížené.');await expect(status).toBeVisible();
  }
  await page.reload();await expect(status).toBeVisible();await expect(status).toHaveClass(/error/);
  expect(writes).toEqual([]);expect(await saved(request)).toEqual(before);
  expect(before.usage_created).toBe(false);
});

test('a successful job links directly to its saved result card even when the other type is selected',async({page,request},testInfo)=>{
  await request.post('/__test__/reset');await request.post('/__test__/underpaints');
  await request.post('/__test__/finish-splattered');
  const before=await saved(request),writes=[];
  page.on('request',r=>{if(['POST','PATCH','DELETE'].includes(r.method()))writes.push(r.url());});
  await open(page,testInfo);
  await expect(page.getByRole('combobox',{name:'Typ lazury',exact:true})).toHaveValue('soft');
  await expect(page.locator('[data-layers-lazura-status]')).toContainText('Rozprskaná · Python je hotová.');
  await page.getByRole('button',{name:'Ukázat výsledek',exact:true}).click();
  const result=page.locator('[data-lazura-card="splattered:lazura-python"]');
  await expect(result).toBeInViewport({ratio:.9});
  await expect(page.getByRole('checkbox',{name:'Zobrazit Rozprskaná · Python',exact:true})).not.toBeChecked();
  expect(writes).toEqual([]);expect(await saved(request)).toEqual(before);
  expect(before.usage_created).toBe(false);
});
