import {test,expect} from '@playwright/test';

const base='/page/12/window/4',image='03_composition/storyboard/012_013/P12W4-03.png';
const inventory=[
  {id:'Water',image:'04_objects/water/storyboard/P12W4-water.png',exists:false},
  {id:'Astrid',image:'04_objects/astrid/storyboard/P12W4-astrid.png',exists:false},
  {id:'Rocks',image:'04_objects/rocks/storyboard/P12W4-rocks.png',exists:true}
];
async function open(page,testInfo){
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}${base}/composition?style=storyboard`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  await page.getByRole('button',{name:'Dekompozice',exact:true}).click();
  await expect(page.getByRole('dialog',{name:'Dekompozice',exact:true})).toBeVisible();
}
async function mockInventory(page,items=inventory){
  await page.route('**/decomposition?**',route=>{
    expect(new URL(route.request().url()).searchParams.get('image')).toBe(image);
    return route.fulfill({json:{image,sha256:'a'.repeat(64),objects:items}});
  });
}
test.beforeEach(async({request})=>{await request.post('/__test__/reset');});

test('the visible decomposition button explains a missing historical inventory without generating',async({page,request},testInfo)=>{
  const before=await (await request.get('/__test__/state')).json(),posts=[];
  page.on('request',r=>{if(r.method()==='POST')posts.push(r.url());});
  await open(page,testInfo);
  await expect(page.locator('[data-decomposition-source]')).toHaveText('P12W4-03.png');
  await expect(page.locator('[data-decomposition-status]')).toContainText('nemá uložený seznam objektů');
  await expect(page.getByRole('button',{name:'Rozložit vybrané objekty',exact:true})).toBeDisabled();
  await page.locator('[data-decomposition-close]').click();
  expect(posts).toEqual([]);expect(await (await request.get('/__test__/state')).json()).toEqual(before);
});

test('decomposition submits only selected original objects and links results without activating layers',async({page,request},testInfo)=>{
  await mockInventory(page);const before=await (await request.get('/__test__/state')).json(),posts=[];
  await page.route('**/decomposition',async route=>{
    posts.push(route.request().postDataJSON());
    await route.fulfill({status:201,json:{status:'generated-needs-visual-review',image,objects:[inventory[1]],outputs:[inventory[1].image]}});
  });
  await open(page,testInfo);
  await expect(page.getByRole('checkbox',{name:'Rocks',exact:true})).toBeDisabled();
  await page.getByRole('checkbox',{name:'Water',exact:true}).uncheck();
  await page.getByRole('button',{name:'Rozložit vybrané objekty',exact:true}).click();
  await expect(page.locator('[data-decomposition-status]')).toContainText('Hotovo');
  expect(posts).toEqual([{image,objects:['Astrid']}]);
  const link=page.locator('.decomposition-object').filter({hasText:'Astrid'}).getByRole('link');
  await expect(link).toHaveAttribute('href',new RegExp('objects\\?image='+encodeURIComponent(inventory[1].image)));
  await expect(page.getByRole('checkbox',{name:'Astrid',exact:true})).toBeDisabled();
  expect(await (await request.get('/__test__/state')).json()).toEqual(before);
});

test('existing outputs remain available for inspection and cannot be overwritten',async({page},testInfo)=>{
  await mockInventory(page,inventory.map(item=>({...item,exists:true})));
  await open(page,testInfo);
  await expect(page.locator('.decomposition-object a')).toHaveCount(3);
  await expect(page.locator('[data-decomposition-status]')).toHaveText('Všechny objekty už jsou v knihovně.');
  await expect(page.locator('[data-decomposition-run]')).toBeDisabled();
});

test('a lost response never repeats a paid request and reload reconnects to generated outputs',async({page},testInfo)=>{
  let finished=false,posts=0;
  await page.route('**/decomposition?**',route=>route.fulfill({json:{image,objects:inventory.map(item=>({...item,exists:finished || item.exists}))}}));
  await page.route('**/decomposition',route=>{posts++;finished=true;return route.abort('failed');});
  await open(page,testInfo);await expect(page.locator('[data-decomposition-run]')).toBeEnabled();
  await page.locator('[data-decomposition-run]').click();
  await expect(page.locator('[data-decomposition-status]')).toContainText('Načti seznam znovu');
  await expect(page.locator('[data-decomposition-run]')).toBeDisabled();
  await page.locator('[data-decomposition-reload]').click();
  await expect(page.locator('.decomposition-object a')).toHaveCount(3);
  await expect(page.locator('[data-decomposition-run]')).toBeDisabled();expect(posts).toBe(1);
});

test('Composition without a saved drawing keeps decomposition visible and disabled',async({page},testInfo)=>{
  await page.route('**/composition/components?**',async route=>{
    const response=await route.fetch(),state=await response.json();
    state.drawing={...state.drawing,available:false,image:null};await route.fulfill({response,json:state});
  });
  const profile=testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}${base}/composition?style=storyboard`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert','');
  const button=page.getByRole('button',{name:'Dekompozice',exact:true});
  await expect(button).toBeVisible();await expect(button).toBeDisabled();
  await expect(button).toHaveAttribute('title','Nejdřív vyber uloženou kompozici.');
});
