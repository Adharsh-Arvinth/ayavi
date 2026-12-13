import io
import re
import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import test_store
from PIL import Image

import server
from cms import SECTIONS


class StudioTests(unittest.TestCase):
    base = 'https://localhost'

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        location = Path(self.temp.name)
        with sqlite3.connect(server.PRIVATE / 'ayavi.sqlite3') as source, sqlite3.connect(location / 'ayavi.sqlite3') as copy:
            source.backup(copy)
        setting = patch.object(server, 'PRIVATE', location)
        setting.start()
        self.addCleanup(setting.stop)
        self.app = test_store.app
        self.admin = self.app.test_client()
        self.guest = self.app.test_client()
        self.password = secrets.token_urlsafe(18)
        result = self.post(self.admin, '/studio-admin/setup',
                           {'code': server.private_secret('admin-setup-code.txt'), 'name': 'Test Studio',
                            'email': 'owner@example.test', 'password': self.password})
        self.assertEqual(result.status_code, 303)
        self.assertEqual(result.location, '/admin')

    def get(self, client, path):
        return client.get(path, base_url=self.base)

    def token(self, client, path):
        response = self.get(client, path)
        return re.search(rb'name="csrf" (?:type="hidden" )?value="([^"]+)"', response.data)[1].decode()

    def post(self, client, path, values, token_path=None):
        return client.post(path, base_url=self.base, data={'csrf': self.token(client, token_path or path), **values})

    def picture(self, color='gold'):
        data = io.BytesIO()
        Image.new('RGB', (70, 56), color).save(data, 'PNG')
        data.seek(0)
        return data

    def upload(self, color='gold', title='atlas.png'):
        response = self.post(self.admin, '/admin/media', {'files': (self.picture(color), title),
                             'folder': 'Campaign', 'alt': 'Test garment'})
        self.assertEqual(response.status_code, 303)
        html = self.get(self.admin, '/admin/media?folder=Campaign').get_data(as_text=True)
        return re.search(r'/catalog-media/([a-f0-9]{32})[^>]*>\s*<h3>' + re.escape(title), html)[1]

    def product(self, gallery, **overrides):
        payload = {'slug': 'test-atlas', 'name': 'Atlas set', 'description': 'Test product',
                   'availability': 'Available', 'fabric': 'Cotton', 'price': '2500', 'sale_price': '2100',
                   'variant_sku': 'ATLAS-M', 'variant_size': 'M', 'variant_color': 'Gold',
                   'variant_stock': '3', 'gallery': gallery}
        return {**payload, **overrides}

    def test_role_gate_login_and_csrf(self):
        self.assertEqual(self.get(self.guest, '/admin').status_code, 302)
        self.assertEqual(self.get(self.guest, '/admin/products').status_code, 404)
        self.assertEqual(self.get(self.guest, '/admin/preview').status_code, 404)
        self.assertEqual(self.admin.post('/admin/products/new', base_url=self.base).status_code, 400)
        self.assertEqual(self.post(self.guest, '/register', {'name': 'Customer', 'email': 'customer-cms@example.test',
                             'password': self.password, 'role': 'admin'}).status_code, 303)
        self.assertEqual(self.get(self.guest, '/admin').status_code, 404)
        self.assertEqual(self.get(self.guest, '/admin/products.csv').status_code, 404)
        self.assertEqual(self.post(self.admin, '/sign-out', {}, '/admin').status_code, 303)
        result = self.post(self.admin, '/studio-admin/sign-in',
                           {'email': 'owner@example.test', 'password': self.password})
        self.assertEqual(result.location, '/admin')

    def test_product_media_collection_and_publish_lifecycle(self):
        first = self.upload()
        before = self.get(self.admin, '/catalog-media/' + first).data
        replacement = self.post(self.admin, '/admin/media', {'files': (self.picture('green'), 'replace.png'),
                                'folder': 'Campaign', 'alt': 'Replacement image', 'replace': first})
        self.assertEqual(replacement.status_code, 303)
        self.assertNotEqual(self.get(self.admin, '/catalog-media/' + first).data, before)
        second = self.upload('blue', 'second.png')
        self.assertNotEqual(first, second)
        self.assertEqual(self.get(self.guest, '/catalog-media/' + first).status_code, 404)
        variant_path = '/catalog-media/' + first + '?view=70.avif'
        self.assertEqual(self.get(self.guest, variant_path).status_code, 404)
        self.assertEqual(self.get(self.admin, variant_path).headers['Cache-Control'], 'no-store')
        result = self.post(self.admin, '/admin/collections',
                           {'slug': 'festive', 'name': 'Festive', 'description': 'Test range', 'visible': 'yes'})
        self.assertEqual(result.status_code, 303)
        draft = self.post(self.admin, '/admin/products/new', self.product([second, first], collections='3'))
        editor = draft.location
        self.assertIsNotNone(editor)
        code = editor.rsplit('/', 1)[-1]
        self.assertEqual(self.get(self.guest, '/pieces/test-atlas').status_code, 404)
        self.assertIn(b'Atlas set', self.get(self.admin, '/admin/preview/products/' + code).data)
        self.assertNotIn(b'/pieces/test-atlas', self.get(self.guest, '/').data)
        self.assertNotIn(b'Atlas set', self.get(self.guest, '/shop?q=Atlas').data)
        self.assertEqual(self.post(self.admin, editor + '/action', {'action': 'publish'}, editor).status_code, 303)
        home = self.get(self.guest, '/').data
        hero = home.split(b'data-campaign>', 1)[1].split(b'</section>', 1)[0]
        self.assertIn(b'>Atlas set</figcaption>', hero)
        self.assertIn(b'>Nizhal</figcaption>', hero)
        homepage = home.split(b'id="gallery"', 1)[1].split(b'</ul>', 1)[0]
        self.assertIn(b'/pieces/test-atlas', homepage)
        self.assertNotIn(b'/pieces/nizhal', homepage)
        self.assertIn(b'/pieces/nizhal', self.get(self.guest, '/shop').data)
        published = self.get(self.guest, '/pieces/test-atlas')
        self.assertIn(b'2,100.00', published.data)
        self.assertIn(second.encode(), published.data)
        self.assertEqual(re.findall(rb'<a class="piece-slide" href="/catalog-media/([^"]+)"', published.data),
                         [second.encode(), first.encode()])
        self.assertNotIn(b'piece-detail-image', published.data)
        self.assertIn(b'Atlas set', self.get(self.guest, '/shop?collection=festive&size=M').data)
        self.assertIn(b'Atlas set', self.get(self.guest, '/shop?availability=Available&max_price=2100').data)
        self.assertNotIn(b'class="catalog-card"', self.get(self.guest, '/shop?availability=Available&max_price=2099.99').data)
        nonce = self.token_value(published, 'enquiry_nonce')
        payload = {'sku': 'ATLAS-M', 'quantity': '4', 'enquiry_nonce': nonce}
        self.assertEqual(self.post(self.guest, '/enquire/test-atlas', payload, '/pieces/test-atlas').status_code, 400)
        offer = self.post(self.guest, '/enquire/test-atlas', {**payload, 'quantity': '3'}, '/pieces/test-atlas')
        self.assertIn(b'Listed price per item: INR 2,100.00', offer.data)
        self.assertIn(b'Product link: https://ayavi.example/pieces/test-atlas', offer.data)
        self.assertEqual(self.get(self.guest, '/catalog-media/' + first).status_code, 200)
        derivative = self.get(self.guest, variant_path)
        self.assertEqual(derivative.content_type, 'image/avif')
        self.assertIn('must-revalidate', derivative.headers['Cache-Control'])
        self.assertIn(b'?view=70.avif', published.data)
        updated = self.product([first], name='Atlas evening', price='3200', variant_stock='17')
        self.assertEqual(self.post(self.admin, editor, updated).status_code, 303)
        self.assertNotIn(b'Atlas evening', self.get(self.guest, '/pieces/test-atlas').data)
        self.assertIn(b'Atlas evening', self.get(self.admin, '/admin/preview/products/' + code).data)
        self.assertEqual(self.post(self.admin, editor + '/action', {'action': 'publish'}, editor).status_code, 303)
        single = self.get(self.guest, '/pieces/test-atlas').data
        self.assertIn(b'3,200.00', single)
        self.assertEqual(single.count(b'class="piece-slide"'), 1)
        self.assertNotIn(b'data-piece-step', single)
        self.assertIn(b'17', self.get(self.admin, '/admin/products.csv').data)
        copy = self.post(self.admin, editor + '/action', {'action': 'duplicate'}, editor)
        self.assertIn(b'Atlas evening copy', self.get(self.admin, copy.location).data)
        self.assertEqual(self.post(self.admin, editor + '/action', {'action': 'unpublish'}, editor).status_code, 303)
        self.assertEqual(self.get(self.guest, '/pieces/test-atlas').status_code, 404)
        self.assertEqual(self.post(self.admin, editor + '/action', {'action': 'archive'}, editor).status_code, 400)
        self.assertEqual(self.post(self.admin, editor + '/action', {'action': 'archive', 'confirm': 'yes'}, editor).status_code, 303)
        self.assertIn(b'Restore as draft', self.get(self.admin, editor).data)
        self.assertEqual(self.post(self.admin, editor + '/action', {'action': 'restore'}, editor).status_code, 303)
        self.assertEqual(self.get(self.guest, '/pieces/test-atlas').status_code, 404)

    def test_content_settings_preview_and_enquiry(self):
        image = self.upload()
        follow_up = self.upload('green', 'campaign-follow-up.png')
        form = {'scope': 'homepage'}
        for index, (key, entry) in enumerate(SECTIONS.items(), 1):
            form[f'position_{key}'] = str(index)
            form[f'heading_{key}'] = entry['heading']
            form[f'subtitle_{key}'] = entry['subtitle']
            form[f'cta_{key}'] = entry['cta']
            form[f'url_{key}'] = entry['url']
            form[f'visible_{key}'] = 'yes'
        form.update(heading_hero='Studio campaign 2', media_hero=image, campaign_media=[follow_up, image, follow_up])
        form.update(campaign_caption_0='First campaign image', campaign_desktop_0='top', campaign_mobile_0='right',
                    campaign_caption_1='Second <campaign> image', campaign_desktop_1='center', campaign_mobile_1='left')
        self.post(self.admin, '/admin/content', {**form, 'campaign_mobile_0': 'invalid'})
        self.assertIn(b'Choose a listed campaign framing option.', self.get(self.admin, '/admin/content').data)
        self.assertEqual(self.post(self.admin, '/admin/content', form).status_code, 303)
        self.assertIn(b'Studio campaign 2', self.get(self.admin, '/admin/preview').data)
        self.assertNotIn(b'Studio campaign 2', self.get(self.guest, '/').data)
        self.assertNotIn(b'First campaign image', self.get(self.guest, '/').data)
        self.assertEqual(self.get(self.guest, '/catalog-media/' + image).status_code, 404)
        self.assertEqual(self.get(self.guest, '/catalog-media/' + follow_up).status_code, 404)
        self.post(self.admin, '/admin/settings', {'scope': 'brand', 'brand': 'Demo Atelier', 'announcement': 'New studio preview',
                  'seo_title': 'Atelier collections', 'logo': image, 'favicon': image,
                  'email': 'studio@example.test', 'store_open': 'yes', 'privacy': 'Demo privacy notice'})
        self.post(self.admin, '/admin/settings', {'scope': 'instagram', 'instagram': 'atelier.test',
                  'instagram_destination': 'https://ig.me/m/atelier.test'})
        self.post(self.admin, '/admin/navigation', {'scope': 'navigation', 'nav_label': 'Browse atelier', 'nav_url': '/shop'})
        for mode in ('Online', 'Hybrid'):
            self.post(self.admin, '/admin/payments', {'scope': 'payment', 'planned_mode': mode, 'provider': 'Razorpay',
                      'currency': 'USD', 'gateway_environment': 'Test', 'gateway_enabled': 'yes', 'checkout_cta': 'Checkout'})
        result = self.post(self.admin, '/admin/content', {'scope': 'publish'})
        self.assertEqual(result.status_code, 303)
        live = self.get(self.guest, '/')
        self.assertIn(b'Studio campaign 2', live.data)
        self.assertIn(b'Browse atelier', live.data)
        self.assertIn(b'New studio preview', live.data)
        self.assertIn(b'Demo Atelier', live.data)
        campaign = live.data.split(b'data-campaign>', 1)[1].split(b'</section>', 1)[0]
        self.assertEqual(campaign.count(b'data-campaign-frame'), 7)
        self.assertLess(campaign.index(image.encode()), campaign.index(follow_up.encode()))
        self.assertIn(b'data-desktop-focal="top" data-mobile-focal="right"', campaign)
        self.assertIn(b'data-desktop-focal="center" data-mobile-focal="left"', campaign)
        self.assertIn(b'First campaign image', campaign)
        self.assertIn(b'Second &lt;campaign&gt; image', campaign)
        self.assertEqual(self.get(self.guest, '/catalog-media/' + follow_up).status_code, 200)
        self.assertEqual(self.get(self.guest, '/catalog-media/' + image).status_code, 200)
        self.assertIn(b'Demo privacy notice', self.get(self.guest, '/policies/privacy').data)
        page = self.get(self.guest, '/pieces/vellai-pura')
        self.assertIn(b'Enquire on Instagram', page.data)
        self.assertNotIn(b'Add to request bag', page.data)
        nonce = re.search(rb'name="enquiry_nonce" value="([^"]+)"', page.data)[1].decode()
        payload = {'sku': 'VELLAI-PURA-M', 'quantity': '2', 'enquiry_nonce': nonce}
        response = self.post(self.guest, '/enquire/vellai-pura', payload, '/pieces/vellai-pura')
        replay = self.post(self.guest, '/enquire/vellai-pura', payload, '/pieces/vellai-pura')
        self.assertEqual(re.search(rb'IG-[A-F0-9]{16}', response.data)[0],
                         re.search(rb'IG-[A-F0-9]{16}', replay.data)[0])
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'https://ig.me/m/atelier.test', response.data)
        self.assertIn(b'https://www.instagram.com/atelier.test/', response.data)
        self.assertIn(b'Quantity: 2', response.data)
        reference = re.search(rb'IG-[A-F0-9]{16}', response.data)[0].decode()
        self.assertIn(reference.encode(), self.get(self.admin, '/admin/enquiries').data)
        self.assertEqual(self.post(self.admin, '/admin/enquiries', {'reference': reference, 'status': 'Contacted'}).status_code, 303)
        self.assertIn(b'<option selected>Contacted</option>', self.get(self.admin, '/admin/enquiries').data)
        self.assertEqual(self.post(self.guest, '/enquire/vellai-pura', {'sku': 'wrong', 'quantity': '2'}, '/pieces/vellai-pura').status_code, 400)

    def test_upload_validation_and_deletion(self):
        bad = self.post(self.admin, '/admin/media', {'files': (io.BytesIO(b'<svg/>'), 'bad.svg')})
        self.assertEqual(bad.status_code, 303)
        self.assertIn(b'Choose a valid', self.get(self.admin, '/admin/media').data)
        item = self.upload()
        edited = self.post(self.admin, '/admin/media/' + item + '/details',
                           {'title': 'Moved garment', 'folder': 'Archive', 'alt': 'Garment'}, '/admin/media')
        self.assertEqual(edited.status_code, 303)
        self.assertIn(b'Moved garment', self.get(self.admin, '/admin/media?folder=Archive').data)
        deleted = self.post(self.admin, '/admin/media/' + item + '/delete', {'confirm': 'yes'}, '/admin/media')
        self.assertEqual(deleted.status_code, 303)
        self.assertEqual(self.get(self.admin, '/catalog-media/' + item).status_code, 404)

    def token_value(self, response, name):
        return re.search(rb'name="' + name.encode() + rb'" value="([^\"]+)"', response.data)[1].decode()

    def test_catalogue_enquiry_prepares_message_without_writing(self):
        with patch.object(server, 'CATALOG_ONLY', True), patch.dict(self.app.extensions, ayavi_catalog_only=True):
            home = self.get(self.guest, '/')
            self.assertIn('s-maxage=60', home.headers['Cache-Control'])
            self.assertNotIn('Set-Cookie', home.headers)
            page = self.get(self.guest, '/pieces/vellai-pura')
            self.assertIn(b'method="get" action="/enquire/vellai-pura"', page.data)
            self.assertNotIn(b'name="csrf"', page.data)
            self.assertEqual(self.get(self.guest, '/profile').status_code, 404)
            incoming = '/enquire/vellai-pura?sku=VELLAI-PURA-M&quantity=2'
            prepared = self.get(self.guest, incoming)
            self.assertEqual(prepared.status_code, 200)
            self.assertIn(b'This catalogue does not store enquiries', prepared.data)
            self.assertIn(b'Quantity: 2', prepared.data)
            self.assertNotIn(b'Website enquiry: IG-', prepared.data)
            self.assertEqual(self.get(self.guest, incoming.replace('PURA-M', 'PURA-Z')).status_code, 400)
            self.assertEqual(self.guest.post(incoming, base_url=self.base).status_code, 404)
        with self.app.app_context():
            self.assertEqual(server.db().execute('SELECT count(*) FROM cms_enquiries').fetchone()[0], 0)

    def test_enquiry_notes_search_export_and_cache_boundaries(self):
        page = self.get(self.guest, '/pieces/vellai-pura')
        response = self.post(self.guest, '/enquire/vellai-pura', {
            'sku': 'VELLAI-PURA-M', 'quantity': '1', 'enquiry_nonce': self.token_value(page, 'enquiry_nonce'),
        }, '/pieces/vellai-pura')
        reference = re.search(rb'IG-[A-F0-9]{16}', response.data)[0].decode()
        self.assertEqual(self.post(self.admin, '/admin/enquiries', {'reference': reference, 'status': 'Contacted',
                         'notes': '=1+1 private note'}).status_code, 303)
        path = '?q=VELLAI-PURA&status=Contacted'
        listing = self.get(self.admin, '/admin/enquiries' + path)
        self.assertIn(b'private note', listing.data)
        self.assertEqual(listing.headers['Cache-Control'], 'no-store')
        self.assertNotIn(reference.encode(), self.get(self.admin, '/admin/enquiries?status=New').data)
        export = self.get(self.admin, '/admin/enquiries.csv' + path)
        self.assertIn(b"'=1+1 private note", export.data)
        self.assertIn(b'Website to Instagram', export.data)
        self.assertEqual(self.get(self.guest, '/admin/enquiries.csv').status_code, 404)
        self.assertNotIn(b'private note', self.get(self.guest, '/pieces/vellai-pura').data)
        with self.get(self.admin, '/style.css') as stylesheet:
            self.assertIn('public, max-age=', stylesheet.headers['Cache-Control'])
            self.assertNotIn('immutable', stylesheet.headers['Cache-Control'])
            self.assertNotIn('Set-Cookie', stylesheet.headers)
            self.assertNotIn('Cookie', stylesheet.vary)
        with self.get(self.guest, '/style.css?v=incorrect') as stale:
            self.assertNotIn('immutable', stale.headers['Cache-Control'])
        with self.get(self.guest, server.asset_url('style.css')) as fingerprinted:
            self.assertEqual(fingerprinted.headers['Cache-Control'], 'public, max-age=31536000, immutable')
        self.assertEqual(self.get(self.guest, '/pieces/vellai-pura').headers['Cache-Control'], 'no-store')
        self.assertEqual(self.post(self.guest, '/saved/DgUCJYjkyoT', {}, '/pieces/vellai-pura').status_code, 303)
        first = self.get(self.guest, '/')
        second = self.get(self.app.test_client(), '/')
        self.assertIn(b'Saved (1)', first.data)
        self.assertEqual(first.headers['Cache-Control'], 'no-store')
        self.assertNotIn(b'Saved (1)', second.data)

    def test_owner_can_close_restock_enquiries(self):
        guest_page = self.get(self.guest, '/pieces/vellai-pura')
        enquiry_form = {'sku': 'VELLAI-PURA-M', 'quantity': '1',
                        'enquiry_nonce': self.token_value(guest_page, 'enquiry_nonce')}
        changes = {'scope': 'brand', 'brand': 'AYAVI', 'store_open': 'yes', 'restock_policy': '1'}
        self.assertEqual(self.post(self.admin, '/admin/settings', changes).status_code, 303)
        self.assertEqual(self.post(self.admin, '/admin/content', {'scope': 'publish'}).status_code, 303)
        self.assertNotIn(b'Enquire on Instagram', self.get(self.guest, '/pieces/vellai-pura').data)
        self.assertEqual(self.post(self.guest, '/enquire/vellai-pura', enquiry_form, '/pieces/vellai-pura').status_code, 403)

    def test_restock_interest_is_product_scoped_and_requires_consent(self):
        path = '/pieces/vellai-pura/restock'
        page = '/pieces/vellai-pura'
        form = {'email': 'Restock@example.test', 'consent': 'yes'}
        self.assertEqual(self.guest.post(path, base_url=self.base, data=form).status_code, 400)
        self.assertEqual(self.post(self.guest, path, {'email': 'invalid', 'consent': 'yes'}, page).status_code, 400)
        self.assertEqual(self.post(self.guest, path, {'email': form['email']}, page).status_code, 400)
        for _ in range(2):
            self.assertEqual(self.post(self.guest, path, form, page).status_code, 303)
        self.assertIn(b'restock interest is recorded', self.get(self.guest, page).data)
        self.assertIn(b'restock@example.test', self.get(self.admin, '/admin/enquiries').data)
        self.assertEqual(self.get(self.guest, '/admin/enquiries').status_code, 404)
        with self.app.app_context():
            rows = server.db().execute('SELECT code,email FROM cms_restock_interest').fetchall()
            self.assertEqual([(row['code'], row['email']) for row in rows], [('DgUCJYjkyoT', 'restock@example.test')])
            self.assertEqual(server.db().execute('SELECT count(*) FROM subscribers').fetchone()[0], 0)

    def test_subscription_management_separates_consent_and_requires_owner(self):
        email = 'membership@example.test'
        page = '/admin/audience'
        self.assertEqual(self.post(self.guest, '/support', {'action': 'subscribe', 'email': email, 'consent': 'yes'}).status_code, 303)
        self.assertEqual(self.post(self.guest, '/pieces/vellai-pura/restock', {'email': email, 'consent': 'yes'}, '/pieces/vellai-pura').status_code, 303)
        self.assertEqual(self.get(self.guest, page).status_code, 404)
        self.assertIn('no-store', self.get(self.admin, page).headers['Cache-Control'])
        self.assertIn(email.encode(), self.get(self.admin, page + '?q=membership').data)
        fields = {'membership': 'restock', 'code': 'DgUCJYjkyoT', 'email': email}
        self.assertEqual(self.post(self.admin, page, fields).status_code, 400)
        self.assertEqual(self.post(self.admin, page, {**fields, 'confirm': 'yes', 'code': ''}).status_code, 400)
        self.assertEqual(self.admin.post(page, base_url=self.base, data={**fields, 'confirm': 'yes'}).status_code, 400)
        self.assertEqual(self.post(self.admin, page, {**fields, 'confirm': 'yes'}).status_code, 303)
        with self.app.app_context():
            self.assertEqual(server.db().execute('SELECT count(*) FROM cms_restock_interest').fetchone()[0], 0)
            self.assertEqual(server.db().execute('SELECT count(*) FROM subscribers').fetchone()[0], 1)
        self.assertEqual(self.post(self.admin, page, {'membership': 'newsletter', 'email': email, 'confirm': 'yes'}).status_code, 303)
        self.assertNotIn(email.encode(), self.get(self.admin, page).data)

    def test_optional_stock_dispatch_measurements_and_zero_price(self):
        photo = self.upload()
        invalid = self.product(photo, price='0', sale_price='1')
        self.assertEqual(self.post(self.admin, '/admin/products/new', invalid).status_code, 400)
        product = self.product(photo, price='0', sale_price='', availability='Made to order', variant_stock='',
                               dispatch_min='4', dispatch_max='6', measurements='Synthetic garment measurement in cm')
        editor = self.post(self.admin, '/admin/products/new', product).location
        self.assertEqual(self.post(self.admin, editor+'/action', {'action': 'publish'}, editor).status_code, 303)
        page = self.get(self.guest, '/pieces/test-atlas').data
        self.assertIn(b'INR 0.00', page)
        self.assertIn(b'Dispatch in 4', page)
        self.assertIn(b'Synthetic garment measurement in cm', page)
        self.assertNotIn(b'class="piece-price"', self.get(self.guest, '/pieces/vellai-pura').data)
        with self.app.test_request_context():
            from cms import products
            atlas = next(item for item in products().values() if item['slug']=='test-atlas')
            self.assertIsNone(atlas['variants'][0]['stock'])
        editor_form = {**product, 'availability': 'Available', 'variant_stock': '2', 'price': '2400.10'}
        self.assertEqual(self.post(self.admin, editor, editor_form).status_code, 303)
        self.assertEqual(self.post(self.admin, editor+'/action', {'action': 'publish'}, editor).status_code, 303)
        published = self.get(self.guest, '/pieces/test-atlas').data
        self.assertIn(b'"price": "2400.10"', published)
        self.assertIn(b'https://schema.org/InStock', published)


if __name__ == '__main__':
    unittest.main()
