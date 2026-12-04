import {test, expect} from '@playwright/test';
import {readFile} from 'node:fs/promises';

test.beforeEach(async ({request}) => {
  await request.post('/__test__/reset');
  await request.post('/__test__/export-book');
});

test('Export selects pages or windows and downloads UTF-8 on computers and phones', async ({page, request}, testInfo) => {
  const profile = testInfo.project.use.isMobile ? 'iphone' : 'mac';
  const before = await (await request.get('/__test__/state')).json();
  await page.goto(`/${profile}`);
  await page.getByRole('link', {name:'Export', exact:true}).click();
  await expect(page).toHaveURL(new RegExp(`/${profile}/export$`));
  await expect(page.locator('#export-format')).toHaveValue('pdf');
  await page.locator('#export-format').selectOption('txt');
  await expect(page.locator('#export-download')).toBeEnabled();
  await expect(page.locator('#export-from')).toHaveValue('12');
  await expect(page.locator('#export-to')).toHaveValue('13');
  await page.locator('#export-from').selectOption('13');
  await expect(page.locator('#export-selection li')).toHaveCount(1);
  let waiting = page.waitForEvent('download');
  await page.getByRole('button', {name:'Stáhnout TXT', exact:true}).click();
  let download = await waiting;
  expect(download.suggestedFilename()).toBe('my-red-star-stranky-13-13.txt');
  let text = await readFile(await download.path(), 'utf8');
  expect(text).toContain('Čerstvý příběh třinácté stránky.');
  expect(text).not.toContain('Browser regression fixture.');
  await expect(page.locator('#export-result')).toBeVisible();
  await expect(page.locator('#export-link')).toHaveAttribute('href', /^blob:/);
  waiting = page.waitForEvent('download');
  await page.locator('#export-link').click();
  expect((await waiting).suggestedFilename()).toBe(download.suggestedFilename());
  await page.locator('#export-unit').selectOption('windows');
  await page.locator('#export-from').selectOption('P12W4');
  await page.locator('#export-to').selectOption('P13W1');
  await expect(page.locator('#export-result')).toBeHidden();
  waiting = page.waitForEvent('download');
  await page.getByRole('button', {name:'Stáhnout TXT', exact:true}).click();
  download = await waiting;
  text = await readFile(await download.path(), 'utf8');
  expect(download.suggestedFilename()).toBe('my-red-star-okna-P12W4-P13W1.txt');
  expect(text).toContain('Aktuální scéna s háčky a čárkami.');
  expect(text).toContain('daniel: Díky za pomoc.');
  expect(text).not.toContain('P12W1 —');
  await page.locator('#export-from').selectOption('P13W1');
  await page.locator('#export-to').selectOption('P12W4');
  await expect(page.locator('#export-download')).toBeDisabled();
  await page.getByRole('button', {name:'Vybrat celou knihu', exact:true}).click();
  await expect(page.locator('#export-download')).toBeEnabled();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect(await (await request.get('/__test__/state')).json()).toEqual(before);
});

test('Export recovers from load and download errors without offering an invalid file', async ({page}) => {
  await page.route('**/export/index', route => route.abort(), {times:1});
  await page.goto('/export');
  await expect(page.locator('#export-feedback')).toContainText('Seznam se nepodařilo načíst.');
  await expect(page.locator('#export-download')).toBeDisabled();
  await page.getByRole('button', {name:'Obnovit seznam', exact:true}).click();
  await expect(page.locator('#export-download')).toBeEnabled();
  await page.locator('#export-format').selectOption('txt');
  await page.route('**/export/txt/download', route => route.fulfill({status:409,
    contentType:'application/json', body:JSON.stringify({error:'Právě probíhá úprava knihy.'})}), {times:1});
  await page.locator('#export-download').click();
  await expect(page.locator('#export-feedback')).toContainText('Právě probíhá úprava knihy.');
  await expect(page.locator('#export-result')).toBeHidden();
  await expect(page.locator('#export-download')).toBeEnabled();
  const waiting = page.waitForEvent('download');
  await page.locator('#export-download').click();
  expect((await waiting).suggestedFilename()).toBe('my-red-star-stranky-12-13.txt');
});

test('Comic PDF prepares separately, downloads repeatedly and switches safely from window TXT', async ({page, request}, testInfo) => {
  const profile = testInfo.project.use.isMobile ? 'iphone' : 'mac';
  const before = await (await request.get('/__test__/state')).json();
  await page.goto(`/${profile}/export`);
  await expect(page.locator('#export-download')).toBeEnabled();
  await page.locator('#export-format').selectOption('txt');
  await page.locator('#export-unit').selectOption('windows');
  await page.locator('#export-from').selectOption('P12W4');
  await page.locator('#export-format').selectOption('pdf');
  await expect(page.locator('#export-unit')).toHaveValue('pages');
  await expect(page.locator('#export-unit')).toBeDisabled();
  await expect(page.locator('#export-from')).toHaveValue('12');
  await page.locator('#export-from').selectOption('13');
  await expect(page.locator('#export-selection li')).toHaveCount(1);
  await page.getByRole('button', {name:'Vytvořit aktuální PDF', exact:true}).click();
  const ready = page.locator('.export-job[data-status="ready"]').first();
  await expect(ready).toContainText('Aktuální PDF je připravené');
  await page.screenshot({path:testInfo.outputPath('prepared-pdf.png'), fullPage:true});
  await expect(page.locator('#export-result')).toBeHidden();
  await expect(ready.getByRole('link', {name:'Stáhnout aktuální PDF', exact:true})).toHaveAttribute('href', /^\/export\/pdf\/jobs\/[a-f0-9]+\/download$/);
  let waiting = page.waitForEvent('download');
  await ready.getByRole('link', {name:'Stáhnout aktuální PDF', exact:true}).click();
  const download = await waiting;
  expect(download.suggestedFilename()).toBe('my-red-star-stranky-13-13.pdf');
  const pdf = await readFile(await download.path());
  expect(pdf.subarray(0, 5).toString()).toBe('%PDF-');
  expect(pdf.toString('latin1').match(/\/Type\s*\/Page\b/g)).toHaveLength(1);
  waiting = page.waitForEvent('download');
  await ready.getByRole('link', {name:'Stáhnout aktuální PDF', exact:true}).click();
  expect((await waiting).suggestedFilename()).toBe(download.suggestedFilename());
  await page.locator('#export-format').selectOption('txt');
  await expect(page.locator('#export-unit')).toBeEnabled();
  await expect(page.locator('#export-result')).toBeHidden();
  await expect(page.locator('#export-download')).toHaveText('Stáhnout TXT');
  await expect(ready).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect(await (await request.get('/__test__/state')).json()).toEqual(before);
});

test('PDF submission failure can be retried and a new export replaces the previous link', async ({page}) => {
  await page.goto('/export');
  await page.locator('#export-format').selectOption('pdf');
  await expect(page.locator('#export-download')).toBeEnabled();
  await page.locator('#export-download').click();
  await expect(page.locator('.export-job[data-status="ready"]')).toHaveCount(1);
  await page.route('**/export/pdf/jobs', route => route.request().method() === 'POST'
    ? route.fulfill({status:422, contentType:'application/json', body:JSON.stringify({error:'Chybí kresba stránky.'})})
    : route.continue());
  await page.locator('#export-download').click();
  await expect(page.locator('#export-feedback')).toContainText('Chybí kresba stránky.');
  await expect(page.locator('#export-result')).toBeHidden();
  await expect(page.locator('#export-link')).not.toHaveAttribute('href');
  await expect(page.locator('.export-job[data-status="ready"]')).toHaveCount(1);
  await expect(page.locator('#export-download')).toBeEnabled();
  await page.unroute('**/export/pdf/jobs');
  await page.locator('#export-download').click();
  await expect(page.locator('.export-job[data-status="ready"]')).toHaveCount(1);
  const waiting = page.waitForEvent('download');
  await page.locator('.export-job').first().getByRole('link', {name:'Stáhnout aktuální PDF', exact:true}).click();
  expect((await waiting).suggestedFilename()).toBe('my-red-star-stranky-12-13.pdf');
});

test('PDF continues after leaving, returning and reloading; download never starts automatically', async ({page, request}, testInfo) => {
  const profile = testInfo.project.use.isMobile ? 'iphone' : 'mac';
  const downloads = [];
  page.on('download', download => downloads.push(download));
  await page.goto(`/${profile}/export`);
  await page.locator('#export-format').selectOption('pdf');
  await expect(page.locator('#export-download')).toBeEnabled();
  const accepted = page.waitForResponse(response => response.url().endsWith('/export/pdf/jobs') && response.request().method() === 'POST');
  await page.locator('#export-download').click();
  const job = await (await accepted).json();
  await expect(page.locator('.export-job').first()).toHaveAttribute('data-job-id', job.id);
  await page.goto(`/${profile}/page/13`);
  await page.locator('.header-export').click();
  await expect(page.locator('.export-job').first()).toHaveAttribute('data-job-id', job.id);
  await expect(page.locator('.export-job[data-status="ready"]')).toHaveCount(1);
  await page.reload();
  await expect(page.locator('.export-job[data-status="ready"]')).toHaveCount(1);
  expect(downloads).toHaveLength(0);
  const state = await (await request.get('/export/pdf/jobs')).json();
  expect(state.jobs).toHaveLength(1);
  expect(state.jobs[0].id).toBe(job.id);
  const waiting = page.waitForEvent('download');
  await page.getByRole('link', {name:'Stáhnout aktuální PDF', exact:true}).click();
  expect((await waiting).suggestedFilename()).toBe('my-red-star-stranky-12-13.pdf');
});

test('only current PDF is offered; source edits remove its link until a new PDF is prepared', async ({page, request}) => {
  await page.goto('/export');
  await expect(page.locator('#export-format')).toHaveValue('pdf');
  await page.getByRole('button', {name:'Vytvořit aktuální PDF', exact:true}).click();
  const ready = page.locator('.export-job[data-status="ready"]');
  await expect(ready).toHaveCount(1);
  const oldURL = await ready.getByRole('link').getAttribute('href');
  const oldPDF = await (await request.get(oldURL)).body();
  await request.post('/__test__/change-wash-source');
  await page.getByRole('button', {name:'Zkontrolovat průběh přípravy', exact:true}).click();
  await expect(page.getByRole('link', {name:'Stáhnout aktuální PDF', exact:true})).toHaveCount(0);
  await expect(page.locator('#export-jobs-feedback')).toContainText('Aktuální PDF zatím není připravené.');
  expect((await request.get(oldURL)).status()).toBe(409);
  await page.reload();
  await expect(page.locator('#export-download')).toBeEnabled();
  await expect(page.locator('.export-job')).toHaveCount(0);
  await page.getByRole('button', {name:'Vytvořit aktuální PDF', exact:true}).click();
  await expect(ready).toHaveCount(1);
  const newURL = await ready.getByRole('link').getAttribute('href');
  expect(newURL).not.toBe(oldURL);
  const fresh = await request.get(newURL);
  expect(fresh.status()).toBe(200);
  expect((await fresh.body()).equals(oldPDF)).toBe(false);
  await page.reload();
  await expect(page.getByRole('link', {name:'Stáhnout aktuální PDF', exact:true})).toHaveCount(1);
});

test('Export button is in the header of the reader, chooser and both workspaces', async ({page}, testInfo) => {
  const profile = testInfo.project.use.isMobile ? 'iphone' : 'mac';
  for (const path of ['', '/page/12', '/page/12/window/1', '/page/12/window/1/composition', '/page/12/window/1/layers']) {
    await page.goto(`/${profile}${path}`);
    if (path.endsWith('/composition') || path.endsWith('/layers')) {
      await expect(page.locator('.window-reader')).not.toHaveAttribute('inert', '');
    }
    const button = page.locator('.masthead .header-export');
    await expect(button).toBeVisible();
    await expect(button).toBeInViewport({ratio:1});
    await expect(button).toHaveAttribute('href', `/${profile}/export`);
    const box = await button.boundingBox();
    expect(box.height).toBeGreaterThanOrEqual(44);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    if (path.includes('/page/') && !path.endsWith('/window/1')) {
      const header = await page.locator('.masthead').boundingBox();
      const content = await page.locator('.reader-page').boundingBox();
      const footer = await page.locator('.reader-bar').boundingBox();
      expect(content.y).toBeGreaterThanOrEqual(header.y + header.height);
      expect(content.y + content.height).toBeLessThanOrEqual(footer.y + 1);
    }
  }
  await page.locator('.masthead .header-export').click();
  await expect(page).toHaveURL(new RegExp(`/${profile}/export$`));
  await expect(page.locator('#export-format')).toBeVisible();
});
