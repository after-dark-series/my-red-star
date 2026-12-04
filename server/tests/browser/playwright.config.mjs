import {defineConfig} from '@playwright/test';
import {fileURLToPath} from 'node:url';

const port=Number(process.env.MRS_BROWSER_TEST_PORT || 8880);
export default defineConfig({
  testDir:'.',testMatch:'*.spec.mjs',fullyParallel:false,workers:1,retries:0,
  timeout:20000,expect:{timeout:7000},
  outputDir:'../../../exports/tests/browser/results',
  reporter:[['list'],['html',{outputFolder:'../../../exports/tests/browser/report',open:'never'}]],
  use:{baseURL:`http://127.0.0.1:${port}`,browserName:'chromium',
    screenshot:'only-on-failure',trace:'retain-on-failure'},
  projects:[
    {name:'desktop',use:{viewport:{width:1280,height:720}}},
    {name:'laptop',use:{viewport:{width:1024,height:768}}},
    {name:'phone',use:{viewport:{width:390,height:844},isMobile:true,hasTouch:true}},
    {name:'phone-landscape',use:{viewport:{width:844,height:390},isMobile:true,hasTouch:true}}
  ],
  webServer:{command:'../../../.venv/bin/python fixture_server.py',
    cwd:fileURLToPath(new URL('.',import.meta.url)),
    url:`http://127.0.0.1:${port}/__test__/health`,reuseExistingServer:false,timeout:30000,
    gracefulShutdown:{signal:'SIGTERM',timeout:5000}}
});
