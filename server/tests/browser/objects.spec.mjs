import {test,expect} from '@playwright/test';

const name='P12W1-test-subject.png';
const image='04_objects/test-subject/foglar/'+name;
async function saved(request){return (await request.get('/__test__/state')).json();}
async function pixel(page,x=0,y=0){
  return page.locator('[data-object-preview]').evaluate(async(img,{x,y})=>{
    await img.decode();const c=document.createElement('canvas');c.width=img.naturalWidth;c.height=img.naturalHeight;
    const ctx=c.getContext('2d');ctx.drawImage(img,0,0);return [...ctx.getImageData(x,y,1,1).data];
  },{x,y});
}
async function open(page,profile){
  await page.goto(`/${profile}/objects`);
  await page.getByRole('button',{name:'📁 test-subject',exact:true}).click();
  await page.getByRole('button',{name:'📁 foglar',exact:true}).click();
  await page.getByRole('button',{name,exact:true}).click();
  await expect(page.getByRole('button',{name:'Odstranit zelené pozadí',exact:true})).toBeEnabled();
}
test.beforeEach(async({request})=>{await request.post('/__test__/reset');});

test('Objects browse and native preview are read-only on desktop and phone',async({page,request},testInfo)=>{
  const before=await saved(request),profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await open(page,profile);
  await expect(page.locator('[data-object-info]')).toHaveText('200 × 160 px · neprůhledný PNG');
  expect(await pixel(page)).toEqual([0,254,0,255]);
  await page.getByRole('combobox',{name:'Podklad náhledu',exact:true}).selectOption('dark');
  await expect(page.locator('[data-object-stage]')).toHaveClass(/backdrop-dark/);
  await expect(page.getByRole('link',{name:'Otevřít celý PNG ↗',exact:true})).toHaveAttribute('href',/revision=/);
  expect(await saved(request)).toEqual(before);
  await page.reload();
  await expect(page.getByRole('button',{name:'Odstranit zelené pozadí',exact:true})).toBeEnabled();
  expect(await pixel(page)).toEqual([0,254,0,255]);
});

test('make background preview compares alpha, then Save replaces the original PNG',async({page,request},testInfo)=>{
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await open(page,profile);const before=await saved(request);
  await page.getByRole('button',{name:'Odstranit zelené pozadí',exact:true}).click();
  await expect(page.locator('[data-object-operation]')).toContainText('Náhled je připravený');
  await expect(page.locator('[data-object-info]')).toHaveText('200 × 160 px · obsahuje průhlednost');
  expect(await pixel(page)).toEqual([0,0,0,0]);
  expect(await pixel(page,100,80)).toEqual([255,255,255,255]);
  expect(await saved(request)).toEqual(before);
  await page.getByRole('button',{name:'Původní',exact:true}).click();
  expect(await pixel(page)).toEqual([0,254,0,255]);
  await page.getByRole('button',{name:'Bez pozadí',exact:true}).click();
  expect(await pixel(page)).toEqual([0,0,0,0]);
  await page.getByRole('button',{name:'Přepsat původní PNG',exact:true}).click();
  await expect(page.locator('[data-object-operation]')).toHaveText('Přepsáno: P12W1-test-subject.png.');
  await expect(page.locator('[data-object-name]')).toHaveText(name);
  const after=await saved(request);
  expect(after.xml_sha256).toBe(before.xml_sha256);expect(after.usage_created).toBe(false);
  expect(Object.keys(after.assets).sort()).toEqual(Object.keys(before.assets).sort());
  for(const [path,hash] of Object.entries(before.assets)) {
    if(path===image)expect(after.assets[path]).not.toBe(hash);
    else expect(after.assets[path]).toBe(hash);
  }
  expect(await pixel(page)).toEqual([0,0,0,0]);
  await page.reload();
  await expect(page.locator('[data-object-info]')).toHaveText('200 × 160 px · obsahuje průhlednost');
  expect(await pixel(page)).toEqual([0,0,0,0]);
  await page.locator('[data-object-close]').click();
  await expect(page.getByRole('button',{name,exact:true})).toBeVisible();
});

test('errors retain the preview and allow retrying a rejected save',async({page,request},testInfo)=>{
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await open(page,profile);const before=await saved(request);
  await page.locator('[data-object-clean]').click();
  await expect(page.locator('[data-object-save]')).toBeVisible();
  let fail=true;
  await page.route('**/objects/library/background/save',async route=>{
    if(fail){fail=false;return route.fulfill({status:409,json:{error:{message:'Obrázek se změnil. Otevři ho znovu.'}}});}
    await route.continue();
  });
  await page.locator('[data-object-save]').click();
  await expect(page.locator('[data-object-operation]')).toContainText('Obrázek se změnil');
  expect(await saved(request)).toEqual(before);
  await expect(page.locator('[data-object-save]')).toBeEnabled();
  await page.locator('[data-object-save]').click();
  await expect(page.locator('[data-object-operation]')).toContainText('Přepsáno:');
});
