const assert = require('node:assert/strict');
const { chromium } = require(process.env.AYAVI_PLAYWRIGHT || 'playwright');
const origin = process.env.AYAVI_TEST_ORIGIN || 'http://127.0.0.1:3097';

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.AYAVI_CHROMIUM, args: ['--no-sandbox'] });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const selected = () => page.locator('.campaign-frame:not([aria-hidden])').evaluate(frame =>
      [...frame.parentElement.querySelectorAll('.campaign-frame')].indexOf(frame));
    await page.addInitScript(() => {
      window.campaignSamples = { blank: false, overlap: false };
      new MutationObserver(() => {
        const frames = [...document.querySelectorAll('.campaign-frame')];
        if (!frames.length) return;
        const showing = frames.filter(frame => !frame.hidden);
        if (!showing.length) window.campaignSamples.blank = true;
        if (showing.length === 2 && showing.every(frame => frame.querySelector('img')?.naturalWidth)) {
          window.campaignSamples.overlap = true;
        }
      }).observe(document, { subtree: true, attributes: true, attributeFilter: ['hidden'] });
    });
    await page.route(/DgmFlECiJk4-03(?:-\d+)?\.webp/, async route => {
      await new Promise(resolve => setTimeout(resolve, 1800));
      await route.continue();
    });
    await page.goto(origin, { waitUntil: 'networkidle' });
    const total = await page.locator('.campaign-frame').count();
    assert.ok(total >= 3);
    const headline = await page.locator('#hero-title').boundingBox();
    const captions = ['Anicham', 'Nizhal', 'Vanam', 'Vellai Pura', 'Sevvanam', 'Manjal Veyil'];
    assert.deepEqual(await page.locator('.campaign-frame figcaption.sr-only').allTextContents(), captions);
    assert.equal(await selected(), 0);
    assert.equal(await page.locator('[data-campaign-step]').count(), 0);
    assert.equal(await page.locator('[data-campaign] button').count(), 0);
    for (let move = 1; move <= total * 2; move++) {
      await page.waitForFunction(target => {
        const frames = [...document.querySelectorAll('.campaign-frame')];
        return frames.indexOf(document.querySelector('.campaign-frame:not([aria-hidden])')) === target;
      }, move % total, { timeout: 12500 });
      assert.deepEqual(await page.locator('#hero-title').boundingBox(), headline);
      const caption = page.locator('.campaign-frame:not([aria-hidden]) figcaption.sr-only');
      assert.equal(await caption.textContent(), captions[move % total]);
      const image = page.locator('.campaign-frame:not([aria-hidden]) .campaign-portrait img');
      assert.equal(await image.evaluate(node => getComputedStyle(node).objectFit), 'contain');
      assert.match(await image.getAttribute('srcset'), /\/assets\/instagram\/[^ ,]+ [1-9][0-9]+w/);
      assert.equal(await page.locator('.campaign-frame:not([aria-hidden]) picture').count(), 1);
    }
    assert.deepEqual(await page.evaluate(() => window.campaignSamples), { blank: false, overlap: true });
    await page.getByRole('button', { name: 'Pause campaign motion' }).press('Space');
    await page.waitForTimeout(5300);
    assert.equal(await selected(), 0);
    await page.getByRole('button', { name: 'Resume campaign motion' }).press('Space');
    await page.evaluate(() => {
      document.activeElement.blur();
      Object.defineProperty(document, 'hidden', { configurable: true, value: true });
      document.dispatchEvent(new Event('visibilitychange'));
    });
    await page.waitForTimeout(5300);
    assert.equal(await selected(), 0);
    await page.evaluate(() => {
      delete document.hidden;
      document.dispatchEvent(new Event('visibilitychange'));
    });
    await page.waitForFunction(() => document.querySelectorAll('.campaign-frame')[1]?.matches(':not([aria-hidden])'));
    assert.deepEqual(errors, []);
    await page.close();

    const staticPage = await browser.newPage({ javaScriptEnabled: false, viewport: { width: 390, height: 850 } });
    await staticPage.goto(origin);
    assert.equal(await staticPage.locator('.campaign-frame:visible').count(), 1);
    assert.equal(await staticPage.locator('.campaign-frame:visible .campaign-portrait img').evaluate(image => getComputedStyle(image).objectPosition), '50% 29%');
    assert.equal(await staticPage.locator('.campaign-frame:visible picture').count(), 1);
    assert.ok(await staticPage.getByRole('link', { name: 'Explore the collection' }).isVisible());
    console.log('Two complete campaign loops, slow image, stable copy, pause, visibility and no-JavaScript passed');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
