import {test, expect} from '@playwright/test';

const base = '/page/12/window/1/layers';
async function saved(request) { return (await request.get('/__test__/state')).json(); }

test('an older failed conversion cannot replace the newest running job after reload', async ({page, request}, testInfo) => {
  await request.post('/__test__/reset'); await request.post('/__test__/layer-foglar');
  const profile = testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.route('**/page/12/window/1/layers/foglar', route => route.fulfill({json: {jobs: [
    {id: 'aaaa-new', key: 'bedroom', status: 'running', created: '2026-11-15T19:00:00Z'},
    {id: 'ffff-old', key: 'bedroom', status: 'failed', created: '2026-11-15T18:00:00Z', error: 'Starší pokus selhal.'}
  ]}}));
  await page.goto(`/${profile}${base}`);
  const button = page.locator('[data-layer-foglar="bedroom"]');
  await expect(button).toContainText('generuje se');
  await expect(button).toBeDisabled();
  await expect(page.locator('[data-layer-key="bedroom"] [data-layer-foglar-feedback]')).toBeHidden();
  await page.reload();
  await expect(button).toContainText('generuje se');
});

test('a failed conversion stays visible beside its layer after preview updates and reload', async ({page, request}, testInfo) => {
  await request.post('/__test__/reset'); await request.post('/__test__/layer-foglar');
  const before = await saved(request), profile = testInfo.project.use.isMobile ? 'iphone' : 'mac';
  let submissions = 0;
  await page.route('**/page/12/window/1/layers/foglar', async route => {
    if (route.request().method() !== 'GET') { submissions++; return route.continue(); }
    await route.fulfill({json: {jobs: [{id: 'failed-max-size', key: 'bedroom', status: 'failed',
      error: 'gpt-image-2.5-sunburst: required 1645x4640 exceeds supported image canvas; split the artwork. No request sent.'}]}});
  });
  await page.goto(`/${profile}${base}`);
  const card = page.locator('[data-layer-key="bedroom"]');
  const feedback = card.locator('[data-layer-foglar-feedback]');
  await expect(feedback).toBeVisible();
  await expect(feedback).toContainText('1645 × 4640 px');
  await expect(feedback).toContainText('vyžaduje zpracování po dílech');
  await expect(feedback).toContainText('s překryvem a následné složení do jednoho PNG');
  await expect(card.locator('[data-layer-foglar]')).toHaveText('Zkusit převod znovu');
  await page.getByRole('button', {name: 'Upravit vrstvu P12W1-bedroom', exact: true}).click();
  await page.locator('#layer-x').fill('1');
  await expect(feedback).toBeVisible();
  await page.locator('[data-layer-reset]').click();
  await page.reload();
  await expect(feedback).toContainText('Požadavek nebyl odeslán.');
  expect(submissions).toBe(0);
  expect((await saved(request)).xml_sha256).toBe(before.xml_sha256);
});

test('a layer conversion survives reload and requires explicit review before use', async ({page, request}, testInfo) => {
  await request.post('/__test__/reset'); await request.post('/__test__/layer-foglar');
  const before = await saved(request), profile = testInfo.project.use.isMobile ? 'iphone' : 'mac';
  const submissions = [];
  page.on('request', r => { if (r.method() === 'POST' && r.url().endsWith('/layers/foglar')) submissions.push(r.postDataJSON()); });
  await page.goto(`/${profile}${base}`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert', '');
  const button = page.locator('[data-layer-foglar="bedroom"]');
  await expect(button).toBeEnabled(); await expect(button).toBeInViewport({ratio: 1});
  const initialLayers = (await (await request.get(base)).json()).layers;
  for (const layer of initialLayers) {
    const eligible = /^04_objects\/(?!frames\/)[^/]+\/storyboard\//.test(layer.image);
    if (eligible) await expect(page.locator(`[data-layer-foglar="${layer.key}"]`)).toBeVisible();
    else await expect(page.locator(`[data-layer-foglar="${layer.key}"]`)).toBeHidden();
  }
  await button.click();
  await expect(button).toContainText('generuje se');
  expect(submissions).toHaveLength(1); expect(submissions[0].key).toBe('bedroom');
  await page.reload();
  await expect(button).toContainText('generuje se'); await expect(button).toBeDisabled();
  await request.post('/__test__/finish-layer-foglar');
  await expect(button).toContainText('Zobrazit návrh'); await expect(button).toBeEnabled();
  const completed = await saved(request);
  expect(completed.xml_sha256).toBe(before.xml_sha256); expect(completed.usage_created).toBe(false);
  await button.click();
  const dialog = page.locator('[data-layer-foglar-review]');
  await expect(dialog).toBeVisible();
  for (const selector of ['[data-layer-foglar-source]', '[data-layer-foglar-result]']) {
    await expect.poll(() => dialog.locator(selector).evaluate(img => img.complete && img.naturalWidth > 0)).toBe(true);
  }
  await expect(dialog.locator('[data-layer-foglar-use]')).toBeInViewport({ratio: 1});
  await page.screenshot({path: testInfo.outputPath('layer-foglar-review.png')});
  await dialog.locator('[data-layer-foglar-close]').click();
  expect((await saved(request)).xml_sha256).toBe(before.xml_sha256);
  await button.click(); await dialog.locator('[data-layer-foglar-use]').click();
  await expect(dialog).not.toBeVisible();
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert', '');
  const layers = (await (await request.get(base)).json()).layers;
  const bedroom = layers.find(layer => layer.key === 'bedroom');
  expect(bedroom.image).toBe('04_objects/bedroom/foglar/P12W1-bedroom-02.png');
  expect(bedroom.scale).toBe(.25);
  await expect(button).toBeHidden();
  expect(submissions).toHaveLength(1);
  const after = await saved(request);
  expect(after.xml_sha256).not.toBe(before.xml_sha256);
  expect(after.layers).toEqual(before.layers);
  expect(after.positions).toEqual(before.positions);
  expect(after.usage_created).toBe(false);
});

test('unsaved placement disables conversion until the draft is cancelled', async ({page, request}, testInfo) => {
  await request.post('/__test__/reset'); await request.post('/__test__/layer-foglar');
  const profile = testInfo.project.use.isMobile ? 'iphone' : 'mac';
  await page.goto(`/${profile}${base}`);
  await expect(page.locator('.window-reader')).not.toHaveAttribute('inert', '');
  const button = page.locator('[data-layer-foglar="bedroom"]');
  await expect(button).toBeEnabled();
  await page.getByRole('button', {name: 'Upravit vrstvu P12W1-bedroom', exact: true}).click();
  await page.locator('#layer-x').fill('1'); await expect(button).toBeDisabled();
  await page.locator('[data-layer-reset]').click(); await expect(button).toBeEnabled();
});
