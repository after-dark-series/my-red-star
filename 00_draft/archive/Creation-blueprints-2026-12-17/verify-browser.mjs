import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync} from 'node:fs';
const root='/Users/landrisek/workspace/my-red-star';
process.env.PLAYWRIGHT_BROWSERS_PATH=root+'/cache/playwright';
const require=createRequire(root+'/server/tests/browser/package.json');
const {chromium}=require('playwright');
const hash=()=>createHash('sha256').update(readFileSync(root+'/02_pages/page10.xml')).digest('hex');
const before=hash();const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});const page=await browser.newPage({viewport:{width:1280,height:900}});const errors=[];const mutations=[];
page.on('pageerror',error=>errors.push(error.message));
await page.route('**/*',route=>{const r=route.request();if(!['GET','HEAD'].includes(r.method())){mutations.push(r.url());if(!r.url().endsWith('/creation/preview'))return route.abort();}return route.continue();});
try{
 await page.goto('http://127.0.0.1:8770/mac/page/10/window/1/layers');
 const state=await(await page.request.get('http://127.0.0.1:8770/page/10/window/1/layers')).json();
 const daniel=state.layers.find(l=>!l.disabled&&l.creation?.kind==='character'&&l.creation.subject==='daniel');
 if(!daniel)throw Error('Missing current independent Daniel recipe');
 const card=page.locator(`[data-layer-key="${daniel.key}"]`);await card.getByRole('button',{name:'Draft a storyboard',exact:true}).click();
 const dialog=page.locator('dialog.creation-dialog');await dialog.waitFor({state:'visible'});
 await page.waitForFunction(()=>{const im=document.querySelector('dialog.creation-dialog img');return im?.complete&&im.naturalWidth>0;});
 await dialog.getByRole('button',{name:'Ukázat generační vstupy'}).click();await dialog.locator('pre').waitFor({state:'visible'});
 const recipeText=await dialog.locator('pre').textContent();if(!recipeText.includes('STORYBOARD')||!recipeText.includes('VLASTNÍ KANONICKÝ AVATAR'))throw Error('Missing actual input roles');
 const x=dialog.locator('input[type=number]').first();await x.fill(String(Number(await x.inputValue())+1));
 await dialog.getByRole('button',{name:'Ukázat generační vstupy'}).click();if(!(await dialog.locator('[role=status]').textContent()).includes('Nejdřív ulož'))throw Error('Unsaved-input review guard missing');
 await page.screenshot({path:root+'/00_draft/archive/Creation-blueprints-2026-12-17/editor.png'});
 await dialog.getByRole('button',{name:'Zavřít',exact:true}).click();
 if(hash()!==before)throw Error('Read/preview changed canonical page');if(errors.length)throw Error(errors.join('\n'));
 const result={status:'PASS',page_errors:errors,mutations_preview_only:mutations.every(url=>url.endsWith('/creation/preview')),xml_unchanged:true,layer_key:daniel.key};
 writeFileSync(root+'/00_draft/archive/Creation-blueprints-2026-12-17/browser-verification.json',JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
}finally{await browser.close();}
