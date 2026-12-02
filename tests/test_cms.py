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
        result = self.post(self.admin, '/admin/collections',
                           {'slug': 'festive', 'name': 'Festive', 'description': 'Test range', 'visible': 'yes'})
        self.assertEqual(result.status_code, 303)
        draft = self.post(self.admin, '/admin/products/new', self.product([second, first], collections='3'))
        editor = draft.location
        self.assertIsNotNone(editor)
        code = editor.rsplit('/', 1)[-1]
        self.assertEqual(self.get(self.guest, '/pieces/test-atlas').status_code, 404)
        self.assertIn(b'Atlas set', self.get(self.admin, '/admin/preview/products/' + code).data)
        self.assertNotIn(b'Atlas set', self.get(self.guest, '/shop?q=Atlas').data)
        self.assertEqual(self.post(self.admin, editor + '/action', {'action': 'publish'}, editor).status_code, 303)
        published = self.get(self.guest, '/pieces/test-atlas')
        self.assertIn(b'2,100.00', published.data)
        self.assertIn(second.encode(), published.data)
        self.assertIn(b'Atlas set', self.get(self.guest, '/shop?collection=festive&size=M').data)
        self.assertEqual(self.get(self.guest, '/catalog-media/' + first).status_code, 200)
        updated = self.product([first, second], name='Atlas evening', price='3200', variant_stock='17')
        self.assertEqual(self.post(self.admin, editor, updated).status_code, 303)
        self.assertNotIn(b'Atlas evening', self.get(self.guest, '/pieces/test-atlas').data)
        self.assertIn(b'Atlas evening', self.get(self.admin, '/admin/preview/products/' + code).data)
        self.assertEqual(self.post(self.admin, editor + '/action', {'action': 'publish'}, editor).status_code, 303)
        self.assertIn(b'3,200.00', self.get(self.guest, '/pieces/test-atlas').data)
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
        form = {'scope': 'homepage'}
        for index, (key, entry) in enumerate(SECTIONS.items(), 1):
            form[f'position_{key}'] = str(index)
            form[f'heading_{key}'] = entry['heading']
            form[f'subtitle_{key}'] = entry['subtitle']
            form[f'cta_{key}'] = entry['cta']
            form[f'url_{key}'] = entry['url']
            form[f'visible_{key}'] = 'yes'
        form.update(heading_hero='Studio campaign 2', media_hero=image)
        self.assertEqual(self.post(self.admin, '/admin/content', form).status_code, 303)
        self.assertIn(b'Studio campaign 2', self.get(self.admin, '/admin/preview').data)
        self.assertNotIn(b'Studio campaign 2', self.get(self.guest, '/').data)
        self.assertEqual(self.get(self.guest, '/catalog-media/' + image).status_code, 404)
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


if __name__ == '__main__':
    unittest.main()
