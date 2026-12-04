import {spawnSync} from 'node:child_process';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';

const require=createRequire(import.meta.url);
const cache=fileURLToPath(new URL('../../../cache/',import.meta.url));
const result=spawnSync(process.execPath,[require.resolve('@playwright/test/cli'),...process.argv.slice(2)],{
  stdio:'inherit',env:{...process.env,PLAYWRIGHT_BROWSERS_PATH:cache+'playwright',
    PYTHONPYCACHEPREFIX:cache+'python',npm_config_cache:cache+'npm'}
});
if(result.error) throw result.error;
process.exit(result.status ?? 1);
