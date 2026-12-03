const { chromium } = require(process.env.AYAVI_PLAYWRIGHT || 'playwright');
const { readFileSync, mkdirSync } = require('node:fs');
const { randomBytes } = require('node:crypto');
const assert = require('node:assert/strict');

const origin = process.env.AYAVI_TEST_ORIGIN || 'http://127.0.0.1:3013';
const privateDir = process.env.AYAVI_TEST_DATA;
const screenshots = process.env.AYAVI_SCREENSHOTS;
if (!privateDir) throw Error('Set AYAVI_TEST_DATA to a fresh isolated backend directory.');
if (screenshots) mkdirSync(screenshots, { recursive: true });

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.AYAVI_CHROMIUM, args: ['--no-sandbox'] });
  try {
    const owner = await browser.newPage({ viewport: { width: 390, height: 844 }, hasTouch: true, reducedMotion: 'reduce' });
    const visitor = await browser.newPage({ viewport: { width: 390, height: 844 }, hasTouch: true, reducedMotion: 'reduce' });
    const errors = [];
    owner.on('pageerror', error => errors.push(error.message));
    visitor.on('pageerror', error => errors.push(error.message));
    assert.equal((await visitor.goto(origin + '/admin/products')).status(), 404);
    await owner.goto(origin + '/studio-admin/setup');
    const password = randomBytes(24).toString('base64url');
    await owner.getByLabel('One-time setup code').fill(readFileSync(privateDir + '/admin-setup-code.txt', 'utf8').trim());
    await owner.getByLabel('Name', { exact: true }).fill('Studio QA');
    await owner.getByLabel('Email', { exact: true }).fill('owner-browser@example.test');
    await owner.getByLabel(/Password/).fill(password);
    await owner.getByRole('button', { name: 'Create account' }).click();
    await owner.waitForURL('**/admin');
    await owner.getByRole('button', { name: 'Sign out' }).click();
    await owner.goto(origin + '/admin/sign-in');
    await owner.getByLabel('Email', { exact: true }).fill('owner-browser@example.test');
    await owner.getByLabel('Password', { exact: true }).fill(password);
    await owner.getByRole('button', { name: 'Sign in', exact: true }).click();
    await owner.waitForURL('**/admin');
    await owner.getByRole('link', { name: 'Media library' }).click();
    await owner.locator('input[type=file]').setInputFiles({
      name: 'browser-cover.webp', mimeType: 'image/webp',
      buffer: readFileSync('assets/catalog/DgUCJYjkyoT-01-480.webp'),
    });
    await owner.getByLabel('Folder').first().fill('Browser fixtures');
    await owner.getByRole('button', { name: 'Save files' }).click();
    await owner.getByText('Media library updated.', { exact: true }).waitFor();
    const file = await owner.locator('.cms-media-grid article').filter({ hasText: 'browser-cover.webp' }).locator('img').getAttribute('src');
    assert.equal((await visitor.goto(origin + file)).status(), 404);

    await owner.goto(origin + '/admin/products/new');
    await owner.getByLabel('Product name').fill('Browser verification set');
    await owner.getByLabel('URL slug').fill('browser-verification');
    await owner.getByLabel('Fabric', { exact: true }).fill('Kota');
    await owner.getByLabel('Regular price').fill('3000');
    await owner.locator('select[name=availability]').selectOption('Available');
    await owner.getByLabel('SKU', { exact: true }).fill('BROWSER-01');
    await owner.getByLabel('Size', { exact: true }).fill('M');
    await owner.getByLabel('Colour', { exact: true }).fill('Ivory');
    await owner.getByLabel('Stock (blank if unknown)', { exact: true }).fill('2');
    await owner.locator('#gallery-choice').selectOption(file.split('/').pop());
    await owner.getByRole('button', { name: 'Add to gallery' }).click();
    assert.equal(await owner.locator('[data-gallery-item]').count(), 1);
    await owner.getByRole('button', { name: 'Save product draft' }).click();
    await owner.getByText('Product draft saved.', { exact: true }).waitFor();
    assert.equal((await visitor.goto(origin + '/pieces/browser-verification')).status(), 404);
    await owner.getByRole('link', { name: 'Preview draft' }).click();
    await owner.getByRole('heading', { name: 'Browser verification set' }).waitFor();
    assert.equal(await owner.getByRole('button', { name: 'Enquire on Instagram' }).count(), 0);
    await owner.getByRole('link', { name: 'Back to the editor' }).click();
    if (screenshots) await owner.screenshot({ path: screenshots + '/studio-product-mobile.jpg', type: 'jpeg', quality: 82 });
    await owner.getByRole('button', { name: 'Publish saved draft' }).click();
    await owner.getByText('Product updated.', { exact: true }).waitFor();
    await visitor.goto(origin + '/pieces/browser-verification');
    assert.ok(await visitor.getByRole('link', { name: 'Request this piece on AYAVI', exact: true }).isVisible());
    await visitor.locator('#piece-variant').selectOption('BROWSER-01');
    await visitor.locator('#piece-quantity').selectOption('2');
    await visitor.getByRole('button', { name: 'Enquire on Instagram' }).click();
    assert.match(await visitor.getByLabel('Your enquiry message').inputValue(), /SKU: BROWSER-01[\s\S]*Quantity: 2/);
    assert.equal(await visitor.getByRole('link', { name: 'Open Instagram' }).getAttribute('href'), 'https://ig.me/m/ayavi.in');
    await visitor.getByRole('button', { name: 'Copy message' }).click();
    await visitor.locator('#copy-status').filter({ hasText: /Message copied|message is selected/ }).waitFor();
    if (screenshots) await visitor.screenshot({ path: screenshots + '/instagram-message-mobile.jpg', type: 'jpeg', quality: 82 });
    await owner.goto(origin + '/admin/enquiries');
    await owner.getByRole('heading', { name: 'Browser verification set' }).waitFor();
    const record = owner.locator('.cms-enquiry').filter({ hasText: 'Browser verification set' });
    await record.locator('select[name=status]').selectOption('Contacted');
    await record.getByLabel('Internal notes').fill('Requested fitting details');
    await record.getByRole('button', { name: 'Save enquiry' }).click();
    await owner.getByText('Enquiry status updated.', { exact: true }).waitFor();
    await owner.reload();
    assert.equal(await record.locator('select[name=status]').inputValue(), 'Contacted');
    assert.equal(await record.getByLabel('Internal notes').inputValue(), 'Requested fitting details');
    for (const route of ['/admin', '/admin/products', '/admin/content', '/admin/navigation', '/admin/collections',
      '/admin/settings', '/admin/payments', '/admin/media', '/admin/inventory', '/admin/enquiries', '/admin/audience']) {
      assert.equal((await owner.goto(origin + route)).status(), 200, route);
      await owner.evaluate(() => document.fonts.ready);
      assert.equal(await owner.evaluate(() => document.documentElement.scrollWidth), 390, route);
      if (screenshots && ['/admin', '/admin/content', '/admin/enquiries', '/admin/audience'].includes(route)) {
        await owner.screenshot({ path: screenshots + '/' + route.slice(1).replaceAll('/', '-') + '-mobile.jpg', type: 'jpeg', quality: 82 });
      }
    }
    await owner.goto(origin + '/admin/content');
    await owner.locator('input[name=heading_fabrics]').fill('Fabric chapter QA');
    const campaignImage = owner.locator('select[name=media_hero]');
    await campaignImage.selectOption(file.split('/').pop());
    await owner.locator('[name=campaign_desktop_0]').selectOption('center');
    await owner.locator('[name=campaign_mobile_0]').selectOption('left');
    await owner.locator('[name=campaign_caption_0]').fill('Campaign crop QA');
    await owner.getByRole('button', { name: 'Save homepage draft' }).click();
    await owner.getByText('Draft saved. Preview before publishing.', { exact: true }).waitFor();
    await owner.locator('.cms-page-heading').getByRole('link', { name: 'Preview saved draft' }).click();
    await owner.getByRole('heading', { name: 'Fabric chapter QA' }).waitFor();
    assert.equal(await owner.locator('[data-campaign-frame] img').first().evaluate(image => getComputedStyle(image).objectPosition), '0% 50%');
    await owner.getByText('Campaign crop QA', { exact: true }).waitFor();
    await visitor.goto(origin + '/');
    assert.equal(await visitor.getByRole('heading', { name: 'Fabric chapter QA' }).count(), 0);
    assert.equal(await visitor.getByText('Campaign crop QA',{ exact: true }).count(), 0);
    await owner.goto(origin + '/admin/content');
    await owner.getByRole('button', { name: 'Publish site changes', exact: true }).click();
    await owner.getByText('Storefront published.', { exact: true }).waitFor();
    await visitor.reload();
    await visitor.getByRole('heading', { name: 'Fabric chapter QA' }).waitFor();
    await visitor.getByText('Campaign crop QA', { exact: true }).waitFor();
    assert.deepEqual(errors, []);
    console.log('Mobile owner onboarding and login, upload, private draft, publishing, public enquiry, copy action, status persistence, and admin page layouts passed.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
