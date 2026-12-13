const { chromium } = require(process.env.AYAVI_PLAYWRIGHT || 'playwright');
const { AxeBuilder } = require(process.env.AYAVI_AXE || '@axe-core/playwright');
const assert = require('node:assert/strict');

const origin = process.env.AYAVI_TEST_ORIGIN || 'http://127.0.0.1:3086';
const routes = ['/', '/shop', '/pieces/vellai-pura', '/pieces/nizhal', '/order.html', '/about', '/support', '/size-guide', '/saved', '/bag', '/profile', '/studio-admin/sign-in'];

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.AYAVI_CHROMIUM, args: ['--no-sandbox'] });
  try {
    for (const width of [320, 390, 430, 768, 1024, 1440, 1920]) {
      const context = await browser.newContext({ viewport: { width, height: 880 }, hasTouch: width <= 430, reducedMotion: 'reduce' });
      const page = await context.newPage();
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      for (const path of routes) {
        const response = await page.goto(origin + path);
        assert.ok(response.ok(), path);
        await page.evaluate(() => document.fonts.ready);
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width, width + path);
        if ([390, 1440].includes(width) && ['/', '/shop', '/about', '/support', '/order.html'].includes(path)) {
          const result = await new AxeBuilder({ page }).withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze();
          assert.deepEqual(result.violations.map(issue => [issue.id, issue.nodes.map(node => node.target)]), [], width + path);
        }
      }
      if (width === 390) {
        await page.goto(origin + '/');
        assert.equal(await page.title(), 'AYAVI');
        assert.equal(await page.locator('.campaign-frame:visible').count(), 1);
        assert.equal(await page.getByRole('button', { name: 'Pause campaign photographs' }).count(), 0);
        await page.getByRole('link', { name: 'Chanderi', exact: true }).click();
        await page.waitForURL('**/#fabric-chanderi');
        await page.getByRole('link', { name: 'Explore Chanderi', exact: true }).click();
        await page.waitForURL('**/shop?q=Chanderi');
        assert.equal(await page.locator('.catalog-card').count(), 2);
        await page.goto(origin + '/shop');
        await page.getByRole('link', { name: 'Kota suit set', exact: true }).click();
        await page.waitForURL('**/shop?fabric=*');
        assert.equal(await page.locator('.catalog-card').count(), 1);
        assert.equal(await page.locator('#shop-update').textContent(), '1 design');
        await page.evaluate(() => history.back());
        await page.locator('.catalog-grid[data-result-count="5"]').waitFor();
        await page.evaluate(() => history.forward());
        await page.locator('.catalog-grid[data-result-count="1"]').waitFor();
        await page.getByRole('link', { name: 'Clear filters' }).click();
        await page.locator('.catalog-grid[data-result-count="5"]').waitFor();
        const card = page.locator('.catalog-views').first();
        await card.scrollIntoViewIfNeeded();
        const box = await card.boundingBox();
        const session = await context.newCDPSession(page);
        const y = Math.round(Math.min(box.y + box.height * .35, 660));
        for (let step = 0; step <= 8; step++) {
          await session.send('Input.dispatchTouchEvent', {
            type: step === 0 ? 'touchStart' : 'touchMove',
            touchPoints: [{ x: Math.round(box.x + box.width * (.80 - step * .065)), y }],
          });
        }
        await session.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
        await page.waitForFunction(() => document.querySelector('.catalog-views').scrollLeft > 100);
        assert.equal(new URL(page.url()).pathname, '/shop');
      }
      if (width === 1440) {
        await page.goto(origin + '/shop');
        const card = page.locator('.catalog-card').first();
        await card.locator('.catalog-primary').hover();
        assert.equal(await card.locator('.catalog-secondary img').count(), 0);
        const alternate = card.getByRole('button', { name: /Alternate photograph/ });
        await alternate.focus();
        await page.keyboard.press('Enter');
        await card.locator('.catalog-media[data-second-view]').waitFor();
        assert.equal(await alternate.getAttribute('aria-pressed'), 'true');
        await alternate.click();
        assert.equal(await alternate.getAttribute('aria-pressed'), 'false');
        assert.equal(await card.locator('.catalog-primary img').evaluate(el => getComputedStyle(el).transform), 'none');
        await page.emulateMedia({ reducedMotion: 'no-preference' });
        const photo = card.locator('.catalog-primary img');
        const bounds = await card.locator('.catalog-views').boundingBox();
        await photo.hover();
        await page.waitForFunction(() => {
          const image = document.querySelector('.catalog-primary img');
          return new DOMMatrixReadOnly(getComputedStyle(image).transform).a > 1.01;
        });
        assert.deepEqual(await card.locator('.catalog-views').boundingBox(), bounds);
        await card.locator('.catalog-media[data-hover-view]').waitFor();
        await page.mouse.move(5, 5);
        assert.equal(await card.locator('.catalog-media[data-hover-view]').count(), 0);
      }
      assert.deepEqual(errors, []);
      await context.close();
      console.log(width, 'passed');
    }
    const fallback = await browser.newPage({ javaScriptEnabled: false, viewport: { width: 390, height: 844 } });
    await fallback.goto(origin + '/shop');
    await fallback.getByRole('link', { name: 'Tussar kurti set', exact: true }).click();
    assert.equal(await fallback.locator('.catalog-card').count(), 1);
    await fallback.getByText('Search and filter', { exact: true }).click();
    await fallback.getByLabel('Search', { exact: true }).fill('unknown');
    await fallback.getByRole('button', { name: 'Apply', exact: true }).click();
    await fallback.getByText('No designs match these filters.', { exact: false }).waitFor();
    await fallback.close();
    console.log('Campaign, product cards, browser history and no-script filters passed');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
