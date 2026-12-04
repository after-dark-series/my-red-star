import {test,expect} from '@playwright/test';

test.beforeEach(async({request})=>{
  await request.post('/__test__/reset');
  await request.post('/__test__/reader-book');
});

test('Mac opens facing pages, turns by spread and keeps window links on their own pages',async({page,request},testInfo)=>{
  const mobile=testInfo.project.use.isMobile;
  const profile=mobile ? 'iphone' : 'mac';
  const before=await (await request.get('/__test__/state')).json();
  await page.goto(`/${profile}/page/3`);
  const images=page.locator('[data-page-image]');
  await expect(images).toHaveCount(mobile ? 1 : 2);
  for(const image of await images.all()) await expect(image).toHaveAttribute('href',/^blob:/);
  await expect(page.locator('.preview-progress')).toBeHidden();
  if(mobile){
    await expect(page.locator('.book-sheet')).toHaveCount(0);
    await expect(page.locator('.page-picker')).toHaveValue('/iphone/page/3');
    await expect(page.getByRole('link',{name:'Předchozí stránka',exact:true})).toHaveAttribute('href','/iphone/page/2');
  }else{
    await expect(page.locator('.book-sheet')).toHaveCount(1);
    await expect(page.getByRole('navigation',{name:'Listování dvojstranami'})).toBeVisible();
    await expect(page.locator('.page-picker')).toHaveValue('/mac/page/2');
    const left=await page.locator('svg[data-reader-page="2"] [data-page-image]').boundingBox();
    const right=await page.locator('svg[data-reader-page="3"] [data-page-image]').boundingBox();
    expect(Math.abs(left.width-right.width)).toBeLessThan(1);
    expect(Math.abs(left.x+left.width-right.x)).toBeLessThan(1);
    await page.getByRole('link',{name:'Další dvojstrana',exact:true}).click();
    await expect(page).toHaveURL(/\/mac\/page\/4$/);
    await expect(page.getByText('Stránka zatím není připravená.',{exact:true})).toBeVisible();
    await expect(page.locator('[data-page-image]')).toHaveCount(1);
    await page.getByRole('link',{name:'Předchozí dvojstrana',exact:true}).click();
  }
  await page.locator(`a[href="/${profile}/page/3/window/1"]`).click();
  await expect(page).toHaveURL(new RegExp(`/${profile}/page/3/window/1$`));
  await expect(page.getByRole('link',{name:/^Layers/})).toBeVisible();
  expect(await (await request.get('/__test__/state')).json()).toEqual(before);
});

test('a failed partner page keeps retry available until both proofs have loaded',async({page},testInfo)=>{
  test.skip(!!testInfo.project.use.isMobile,'Facing-page reader is the Mac profile.');
  await page.route('**/page/3?format=webp*',route=>route.fulfill({status:422,contentType:'application/json',
    body:JSON.stringify({error:{message:'Partner unavailable'}})}),{times:1});
  await page.goto('/mac/page/2');
  await expect(page.locator('[data-preview-retry]')).toBeVisible();
  await expect(page.locator('svg[data-reader-page="2"] [data-page-image]')).toHaveAttribute('href',/^blob:/);
  await expect(page.locator('svg[data-reader-page="3"] [data-page-image]')).not.toHaveAttribute('href',/^blob:/);
  await page.getByRole('button',{name:'Zkusit znovu',exact:true}).click();
  for(const image of await page.locator('[data-page-image]').all()) await expect(image).toHaveAttribute('href',/^blob:/);
  await expect(page.locator('.preview-progress')).toBeHidden();
});
