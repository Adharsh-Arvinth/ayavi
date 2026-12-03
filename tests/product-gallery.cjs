const assert = require('node:assert/strict');
const { chromium } = require(process.env.AYAVI_PLAYWRIGHT || 'playwright');
const { AxeBuilder } = require(process.env.AYAVI_AXE || '@axe-core/playwright');

const origin = process.env.AYAVI_TEST_ORIGIN || 'http://127.0.0.1:3077';
const products = { 'vellai-pura': 8, sevvanam: 10, 'manjal-veyil': 10 };

async function assertPhoto(page, number, total) {
  await page.waitForFunction(expected => document.querySelector('.piece-gallery-count').textContent.trim() === expected,
    `${number} / ${total}`);
  assert.equal(await page.locator('[data-piece-jump][aria-current]').getAttribute('data-piece-jump'), String(number - 1));
}

async function gesture(cdp, start, end) {
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: start });
  for (let step = 1; step <= 8; step++) {
    await cdp.send('Input.dispatchTouchEvent', {
      type: 'touchMove',
      touchPoints: start.map((point, index) => ({
        x: point.x + (end[index].x - point.x) * step / 8,
        y: point.y + (end[index].y - point.y) * step / 8,
        id: point.id,
      })),
    });
  }
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
}

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.AYAVI_CHROMIUM, args: ['--no-sandbox'] });
  try {
    for (const [slug, total] of Object.entries(products)) {
      for (const width of [390, 768, 1440]) {
        const context = await browser.newContext({ viewport: { width, height: 900 }, hasTouch: width < 1000, reducedMotion: 'reduce' });
        const page = await context.newPage();
        const consoleErrors = [];
        const brokenAssets = [];
        page.on('pageerror', error => consoleErrors.push(error.message));
        page.on('console', entry => { if (entry.type() === 'error') consoleErrors.push(entry.text()); });
        page.on('response', response => { if (response.status() >= 400) brokenAssets.push(response.url()); });
        await page.goto(`${origin}/pieces/${slug}`, { waitUntil: 'networkidle' });
        assert.equal(await page.locator('.piece-slide').count(), total);
        assert.equal(await page.locator('.piece-editorial img').count(), 3);
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
        await assertPhoto(page, 1, total);
        await page.getByRole('button', { name: 'Next product photo' }).click();
        await assertPhoto(page, 2, total);
        await page.locator('.piece-track').press('ArrowRight');
        await assertPhoto(page, 3, total);
        await page.locator('.piece-track').press('Home');
        await assertPhoto(page, 1, total);
        if (width === 390) {
          await page.waitForFunction(() => document.querySelector('.piece-track').scrollLeft === 0);
          await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
          const cdp = await page.context().newCDPSession(page);
          const rect = await page.locator('.piece-track').boundingBox();
          const y = Math.round(rect.y + 170);
          await gesture(cdp, [{ x: 335, y, id: 1 }], [{ x: 55, y, id: 1 }]);
          await assertPhoto(page, 2, total);
          assert.equal(await page.locator('.photo-dialog').isVisible(), false);
          const top = await page.evaluate(() => window.scrollY);
          await gesture(cdp, [{ x: 145, y: y + 160, id: 1 }], [{ x: 143, y, id: 1 }]);
          await page.waitForFunction(start => window.scrollY > start + 25, top);
          await assertPhoto(page, 2, total);
        }
        if (width === 1440) {
          const rect = await page.locator('.piece-track').boundingBox();
          const y = rect.y + 170;
          await page.mouse.move(rect.x + rect.width * .8, y);
          await page.mouse.down();
          await page.mouse.move(rect.x + rect.width * .2, y, { steps: 12 });
          await page.mouse.up();
          await assertPhoto(page, 2, total);
          assert.equal(await page.locator('.photo-dialog').isVisible(), false);
          await page.mouse.move(rect.x + rect.width / 2, y);
          await page.mouse.wheel(rect.width, 0);
          await assertPhoto(page, 3, total);
        }
        await page.getByRole('button', { name: `Show photo 4 of ${total}` }).click();
        await assertPhoto(page, 4, total);
        await page.locator('.piece-slide').nth(3).click();
        const dialog = page.getByRole('dialog');
        await dialog.waitFor();
        assert.equal(await page.locator('#photo-count').textContent(), `4 of ${total}`);
        if (width === 390) {
          const cdp = await page.context().newCDPSession(page);
          const rect = await page.locator('.viewer-frame').boundingBox();
          const y = Math.round(rect.y + 150);
          await gesture(cdp, [{ x: 140, y, id: 1 }, { x: 240, y, id: 2 }], [{ x: 45, y, id: 1 }, { x: 335, y, id: 2 }]);
          assert.equal(await page.locator('#zoom-photo').getAttribute('aria-pressed'), 'true');
          await page.locator('#viewer-photo').evaluate(image => image.decode());
          const before = await page.locator('#viewer-photo').evaluate(image => image.style.getPropertyValue('--photo-x'));
          await gesture(cdp, [{ x: 140, y, id: 1 }], [{ x: 180, y, id: 1 }]);
          assert.notEqual(await page.locator('#viewer-photo').evaluate(image => image.style.getPropertyValue('--photo-x')), before);
          await page.locator('#zoom-photo').click();
          await page.touchscreen.tap(190, y);
          await page.touchscreen.tap(190, y);
          assert.equal(await page.locator('#zoom-photo').getAttribute('aria-pressed'), 'true');
        }
        await page.keyboard.press('ArrowRight');
        assert.equal(await page.locator('#photo-count').textContent(), `5 of ${total}`);
        await page.keyboard.press('Escape');
        await dialog.waitFor({ state: 'hidden' });
        await assertPhoto(page, 5, total);
        await page.waitForFunction(() => document.activeElement.dataset.photoIndex === '4');
        if (width !== 768) {
          const result = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze();
          assert.deepEqual(result.violations.filter(issue => ['serious', 'critical'].includes(issue.impact))
            .map(issue => ({ id: issue.id, targets: issue.nodes.map(node => node.target) })), []);
          console.log(slug, width, 'axe violations', result.violations.map(issue => issue.id));
        }
        assert.deepEqual(consoleErrors, []);
        assert.deepEqual(brokenAssets, []);
        await context.close();
      }
    }
    const noScripts = await browser.newPage({ javaScriptEnabled: false, viewport: { width: 390, height: 844 } });
    await noScripts.goto(origin + '/pieces/vellai-pura');
    assert.equal(await noScripts.locator('.piece-track').evaluate(track => getComputedStyle(track).display), 'grid');
    assert.equal(await noScripts.locator('.piece-slide').count(), 8);
    assert.equal(await noScripts.locator('.piece-slide img').count(), 8);
    const second = noScripts.locator('.piece-slide').nth(1);
    const original = await second.getAttribute('href');
    await second.click();
    assert.equal(new URL(noScripts.url()).pathname, original);
    await noScripts.close();

    const motion = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    await motion.goto(origin + '/pieces/manjal-veyil');
    const mount = motion.locator('.piece-slide-mount').first();
    await mount.hover({ position: { x: 200, y: 220 } });
    assert.equal(await mount.evaluate(el => getComputedStyle(el).transform), 'none');
    assert.equal(await mount.evaluate(el => getComputedStyle(el).borderTopLeftRadius), '0px');
    const detail = motion.locator('.piece-detail-card').first();
    await detail.scrollIntoViewIfNeeded();
    assert.ok(await detail.evaluate(el => el.getAnimations().length || el.classList.contains('piece-reveal-entered')));
    const progress = motion.locator('.piece-reading-progress');
    await motion.waitForFunction(() => Number(document.querySelector('.piece-reading-progress').style.getPropertyValue('--piece-progress')) > 0);
    assert.ok(await progress.isVisible());
    await motion.close();
    console.log('Three product galleries passed at 390, 768 and 1440 px, including gesture navigation, zoom, no-script links and motion.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
