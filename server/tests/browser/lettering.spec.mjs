import {test, expect} from '@playwright/test';

const base = '/page/12/window/4';
const text = '<labels><label placement="upper left"><text>Šest dní před zmizením.</text></label></labels>'
  + '<bubbles><bubble speaker="eli" placement="lower left" tail="vlevo"><text>Bude horko.</text></bubble></bubbles>';
async function saved(request) { return (await request.get('/__test__/state')).json(); }

test.beforeEach(async ({request}) => {
  await request.post('/__test__/reset');
  const state = await (await request.get(base + '/xml')).json();
  state.xml = state.xml.replace('</generation>', text + '</generation>');
  const response = await request.put(base + '/xml', {data: state});
  expect(response.ok()).toBe(true);
});

test('lettering toggles and enlarges with the live proof in both workspaces', async ({page, request}, testInfo) => {
  const before = await saved(request);
  const profile = testInfo.project.use.isMobile ? 'iphone' : 'mac';
  for (const mode of ['layers', 'composition']) {
    await page.goto(`/${profile}${base}/${mode}`);
    await expect(page.locator('.window-reader')).not.toHaveAttribute('inert', '');
    const overlay = page.locator('.window-stage [data-window-lettering]');
    const toggle = page.getByRole('button', {name: 'Bubliny a popisky', exact: true});
    await expect(overlay).toHaveAttribute('visibility', 'visible');
    await expect(overlay).toContainText('Šest dní');
    await expect(overlay).toContainText('Bude horko.');
    for (const shape of await overlay.locator('rect,path').all()) {
      await expect(shape).toHaveCSS('fill', 'rgb(244, 232, 210)');
    }
    await expect(toggle).toBeInViewport({ratio: 1});
    await page.locator('[data-window-enlarge]').click();
    const detail = page.locator('.reference-preview:visible');
    await expect(detail.locator('svg [data-window-lettering]')).toHaveAttribute('visibility', 'visible');
    for (const shape of await detail.locator('svg [data-window-lettering] rect,svg [data-window-lettering] path').all()) {
      await expect(shape).toHaveCSS('fill', 'rgb(244, 232, 210)');
    }
    await expect(detail.locator('svg image')).toHaveAttribute('href', /^(data:|blob:|\/)/);
    await detail.getByRole('button', {name: 'Zavřít ×'}).click();
    await toggle.click();
    await expect(overlay).toHaveAttribute('visibility', 'hidden');
    await page.reload();
    await expect(page.locator('.window-reader')).not.toHaveAttribute('inert', '');
    await expect(overlay).toHaveAttribute('visibility', 'hidden');
    await toggle.click();
    await expect(overlay).toHaveAttribute('visibility', 'visible');
    await page.screenshot({path: testInfo.outputPath(`lettering-${mode}.png`)});
    expect(await saved(request)).toEqual(before);
  }
});
