const { chromium, firefox } = require(process.env.AYAVI_PLAYWRIGHT || 'playwright');
const { mkdirSync } = require('node:fs');
const assert = require('node:assert/strict');

const origin = process.env.AYAVI_TEST_ORIGIN || 'http://127.0.0.1:3010';
const screenshotDir = process.env.AYAVI_SCREENSHOTS;
if (screenshotDir) mkdirSync(screenshotDir, { recursive: true });

(async () => {
  const browser = process.env.AYAVI_BROWSER === 'firefox'
    ? await firefox.launch()
    : await chromium.launch({ executablePath: process.env.AYAVI_CHROMIUM, args: ['--no-sandbox'] });
  try {
    for (const [label, width, height] of [['small-phone', 320, 720], ['mobile', 390, 844],
      ['tablet', 768, 1024], ['landscape-tablet', 1024, 768], ['desktop', 1440, 1050]]) {
      const page = await browser.newPage({ viewport: { width, height }, hasTouch: width < 1050, reducedMotion: 'reduce' });
      page.setDefaultTimeout(7500);
      const errors = [];
      const failedAssets = [];
      page.on('pageerror', error => errors.push(error.message));
      page.on('response', response => {
        if (response.url().startsWith(origin) && response.status() >= 400) failedAssets.push(response.url());
      });
      const paths = [['home', '/'], ['lookbook', '/#lookbook'], ['collection', '/shop'], ['product', '/pieces/manjal-veyil'],
        ['order', '/order.html'], ['account', '/sign-in'], ['support', '/support']];
      for (const [name, path] of paths) {
        const response = await page.goto(origin + path);
        if (response) assert.equal(response.status(), 200);
        await page.evaluate(() => document.fonts.ready);
        if (name === 'lookbook') await page.locator('#lookbook').scrollIntoViewIfNeeded();
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width, path);
        if (screenshotDir && ['mobile', 'tablet', 'desktop'].includes(label)) {
          await page.screenshot({ path: screenshotDir + '/after-' + name + '-' + label + '.jpg', type: 'jpeg', quality: 78 });
        }
      }
      await page.goto(origin + '/shop');
      if (width <= 800) {
        await page.getByText('Menu', { exact: true }).click();
        assert.ok(await page.getByRole('navigation', { name: 'Mobile navigation' }).getByRole('link', { name: 'Saved designs' }).isVisible());
        await page.getByText('Menu', { exact: true }).click();
      }
      if (width <= 650) await page.getByText('Search and filter', { exact: true }).click();
      await page.getByLabel('Search', { exact: true }).fill('yellow');
      await page.getByLabel('Color', { exact: true }).selectOption('Yellow');
      await page.getByRole('button', { name: 'Apply' }).click();
      assert.equal(await page.locator('.catalog-card').count(), 1);
      await page.getByRole('button', { name: 'Save Manjal Veyil' }).click();
      await page.goto(origin + '/saved');
      assert.equal(await page.locator('.catalog-card').count(), 1);
      await page.getByRole('link', { name: 'View Manjal Veyil', exact: true }).click();
      await page.getByRole('link', { name: 'Open Manjal Veyil photos' }).click();
      assert.ok(await page.locator('.photo-dialog').isVisible());
      await page.getByRole('button', { name: 'Zoom', exact: true }).click();
      assert.equal(await page.getByRole('button', { name: 'Zoom', exact: true }).getAttribute('aria-pressed'), 'true');
      await page.keyboard.press('ArrowRight');
      assert.equal(await page.locator('#photo-count').textContent(), '2 of 10');
      if (width < 1050) {
        const photo = page.locator('#viewer-photo');
        await photo.dispatchEvent('pointerdown', { pointerType: 'touch', pointerId: 17, clientX: 190, clientY: 170 });
        await photo.dispatchEvent('pointerup', { pointerType: 'touch', pointerId: 17, clientX: 95, clientY: 176 });
        assert.equal(await page.locator('#photo-count').textContent(), '3 of 10');
      }
      await page.keyboard.press('Escape');
      await page.getByLabel('Choose a size').selectOption('M');
      await page.getByRole('button', { name: 'Add to request bag' }).click();
      await page.getByLabel('Quantity').fill('2');
      await page.getByRole('button', { name: 'Update' }).click();
      assert.equal(await page.getByLabel('Quantity').inputValue(), '2');
      await page.getByRole('link', { name: 'Continue to request checkout' }).click();
      await page.evaluate(() => document.fonts.ready);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
      if (screenshotDir && ['mobile', 'tablet', 'desktop'].includes(label)) {
        await page.screenshot({ path: screenshotDir + '/after-checkout-' + label + '.jpg', type: 'jpeg', quality: 78 });
      }
      await page.getByLabel('Name', { exact: true }).fill('Browser QA');
      await page.getByLabel('Email', { exact: true }).fill(label + '-qa@example.test');
      await page.getByLabel('Delivery city').fill('Chennai');
      await page.getByLabel('Postcode').fill('600001');
      await page.getByRole('button', { name: 'Submit request' }).click();
      assert.match(await page.locator('h1').textContent(), /Request received/);
      const reference = await page.locator('.receipt-panel dd').first().textContent();
      const tracking = await page.locator('.tracking-code').textContent();
      await page.getByRole('link', { name: 'Track your request' }).click();
      await page.getByLabel('Request reference').fill(reference);
      await page.getByLabel('Private tracking code').fill(tracking);
      await page.getByRole('button', { name: 'Find request' }).click();
      assert.match(await page.locator('.order-record').textContent(), /Submitted/);
      assert.deepEqual(errors, []);
      assert.deepEqual(failedAssets, []);
      console.log(label + ' passed');
      await page.close();
    }
    const noScripts = await browser.newPage({ javaScriptEnabled: false });
    await noScripts.goto(origin + '/#lookbook');
    assert.equal(await noScripts.locator('#gallery>li:visible').count(), 3);
    console.log('Server-rendered lookbook passed without JavaScript');
    if (process.env.AYAVI_AXE) {
      const { AxeBuilder } = require(process.env.AYAVI_AXE);
      const context = await browser.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: 'reduce' });
      const page = await context.newPage();
      const totals = {};
      for (const path of ['/', '/shop', '/pieces/manjal-veyil', '/order.html', '/support', '/sign-in']) {
        await page.goto(origin + path);
        const result = await new AxeBuilder({ page }).withTags(['wcag2a','wcag2aa','wcag21a','wcag21aa']).analyze();
        totals[path] = result.violations.map(v => ({ id: v.id, nodes: v.nodes.map(n => n.target) }));
      }
      console.log('Axe results ' + JSON.stringify(totals));
      assert.ok(Object.values(totals).every(violations => violations.length === 0));
      await context.close();
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
