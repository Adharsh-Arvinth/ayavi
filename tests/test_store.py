import io
import json
import os
import re
import secrets
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

temporary_data = tempfile.TemporaryDirectory()
os.environ['AYAVI_DATA'] = temporary_data.name
os.environ['AYAVI_PUBLIC_URL'] = 'https://ayavi.example'
os.environ['AYAVI_INDEXING_ENABLED'] = '1'
from server import PRIVATE, app, asset_url


class StoreTests(unittest.TestCase):
    base = 'https://localhost'

    def setUp(self):
        self.client = app.test_client()
        self.password = secrets.token_urlsafe(22)

    def get(self, path, client=None):
        return (client or self.client).get(path, base_url=self.base)

    def post(self, path, data, client=None):
        return (client or self.client).post(path, base_url=self.base, data=data)

    def token(self, path, name='csrf', client=None):
        html = self.get(path, client).get_data(as_text=True)
        return re.search(fr'name="{name}" (?:type="hidden" )?value="([^"]+)"', html)[1]

    def signup(self, email=None):
        return self.post('/register', {
            'csrf': self.token('/register'), 'email': email or f'{secrets.token_hex(4)}@example.test',
            'password': self.password, 'name': 'Test customer', 'role': 'admin',
        })

    def add(self, code='DgUCJYjkyoT', slug='vellai-pura', size='M', quantity='1'):
        return self.post('/bag/add', {
            'csrf': self.token('/pieces/' + slug), 'design': code,
            'size': size, 'quantity': quantity,
        })

    def submit(self):
        payload = {'csrf': self.token('/checkout'), 'nonce': self.token('/checkout', 'nonce'),
                       'name': 'Test shopper', 'email': f'{secrets.token_hex(4)}@example.test',
                       'city': 'Chennai', 'postcode': '600001', 'notes': 'Test fit notes', 'save_delivery': 'yes'}
        return self.post('/checkout', payload), payload

    def test_catalog_search_filters_sort_and_empty(self):
        html = self.get('/shop?q=chanderi&category=Suit+sets&color=Yellow&size=M').data
        self.assertIn(b'Manjal Veyil', html)
        self.assertEqual(html.count(b'class="catalog-card"'), 1)
        self.assertIn(b'No designs match', self.get('/shop?q=zzz').data)
        self.assertNotIn(b'Reel cover', self.get('/').data)

    def test_canonical_sitemap_and_status(self):
        self.assertIn(b'https://ayavi.example/pieces/manjal-veyil', self.get('/sitemap.xml').data)
        self.assertIn(b'rel="canonical"', self.get('/pieces/manjal-veyil').data)
        product = self.get('/pieces/manjal-veyil').data
        scripts = [json.loads(body) for body in re.findall(rb'<script type="application/ld\+json">([^<]+)</script>', product)]
        self.assertEqual(scripts[0]['@type'], 'Product')
        self.assertGreater(len(scripts[0]['image']), 1)
        self.assertNotIn('offers', scripts[0])
        self.assertEqual(scripts[1]['@type'], 'BreadcrumbList')
        self.assertIn(b'https://ayavi.example/collections/suit-sets', self.get('/sitemap.xml').data)
        self.assertEqual(self.get('/collections/suit-sets').status_code, 200)
        self.assertNotIn('X-Robots-Tag', self.get('/policies/shipping').headers)
        self.assertIn('noindex', self.get('/saved').headers['X-Robots-Tag'])
        with patch('server.INDEXING_APPROVED', False):
            self.assertEqual(self.get('/sitemap.xml').status_code, 404)
            self.assertIn(b'Disallow: /\n', self.get('/robots.txt').data)
            self.assertIn('noindex', self.get('/').headers['X-Robots-Tag'])
        self.assertIn(b'Sold out', self.get('/pieces/manjal-veyil').data)
        self.assertEqual(self.get('/checkout').headers['X-Robots-Tag'], 'noindex, nofollow')

    def test_bag_quantity_validation_update_and_removal(self):
        self.assertEqual(self.add(quantity='0').status_code, 400)
        self.assertEqual(self.add(size='wrong').status_code, 400)
        self.assertEqual(self.add().status_code, 303)
        data = {'csrf': self.token('/bag'), 'design': 'DgUCJYjkyoT', 'size': 'M', 'quantity': '3', 'action': 'update'}
        self.assertEqual(self.post('/bag', data).status_code, 303)
        self.assertIn(b'value="3"', self.get('/bag').data)
        self.assertEqual(self.post('/bag', {**data, 'action': 'remove'}).status_code, 303)
        self.assertIn(b'Your bag is empty', self.get('/bag').data)

    def test_product_gallery_has_native_links_and_distinct_detail_crops(self):
        for slug, count in (('vellai-pura', 8), ('sevvanam', 10), ('manjal-veyil', 10)):
            with self.subTest(slug=slug):
                page = self.get('/pieces/' + slug).get_data(as_text=True)
                slides = re.findall(r'<a class="piece-slide" href="([^"]+)"', page)
                crops = re.findall(r'<img class="piece-detail-image" src="([^"]+)"', page)
                self.assertEqual(len(set(slides)), count)
                self.assertEqual(len(slides), count)
                self.assertEqual(len(crops), 3)
                self.assertEqual(len(set(crops)), 3)
                self.assertTrue(set(slides).isdisjoint(crops))
                self.assertNotIn('A closer look', page)
                for src in crops:
                    response = self.get(src)
                    self.assertEqual(response.status_code, 200)
                    response.close()

    def test_campaign_asset_versions_are_immutable_only_for_matching_content(self):
        asset = 'assets/catalog/product-gallery/DgUCJYjkyoT-02-480.avif'
        for path, immutable in (('/' + asset, False), ('/' + asset + '?v=111111111111', False), (asset_url(asset), True)):
            with self.get(path) as response:
                self.assertEqual(response.status_code, 200)
                self.assertEqual('immutable' in response.headers['Cache-Control'], immutable)

    def test_product_page_preserves_sold_out_enquiry_form(self):
        path = '/pieces/manjal-veyil'
        page = self.get(path).get_data(as_text=True)
        self.assertIn('Request a restock on AYAVI', page)
        self.assertIn('method="post" action="/enquire/manjal-veyil"', page)
        self.assertIn('name="sku"', page)
        self.assertIn('name="quantity"', page)
        fields = {'sku': 'MANJAL-VEYIL-M', 'quantity': '2', 'enquiry_nonce': self.token(path, 'enquiry_nonce')}
        self.assertEqual(self.post('/enquire/manjal-veyil', fields).status_code, 400)
        reply = self.post('/enquire/manjal-veyil', {**fields, 'csrf': self.token(path)})
        self.assertEqual(reply.status_code, 200)
        self.assertIn(b'SKU: MANJAL-VEYIL-M', reply.data)
        self.assertIn(b'Quantity: 2', reply.data)

    def test_wishlist_survives_customer_signin(self):
        csrf = self.token('/pieces/vellai-pura')
        self.assertEqual(self.post('/saved/DgUCJYjkyoT', {'csrf': csrf}).status_code, 303)
        self.assertIn(b'Remove Vellai Pura from saved designs', self.get('/saved').data)
        self.assertEqual(self.signup().status_code, 303)
        self.assertIn(b'Remove Vellai Pura from saved designs', self.get('/saved').data)
        self.assertEqual(self.get('/studio-admin').status_code, 404)

    def test_guest_request_tracking_csrf_and_replay(self):
        self.assertEqual(self.add().status_code, 303)
        cookie = None
        self.token('/checkout', 'nonce')
        cookie = self.client.get_cookie('ayavi_session').value
        response, data = self.submit()
        self.assertEqual(response.status_code, 303)
        html = self.get('/confirmation').get_data(as_text=True)
        reference = re.search(r'AY-[A-F0-9]{12}', html)[0]
        tracking = re.search(r'class="tracking-code">([a-f0-9]{32})', html)[1]
        second = app.test_client()
        self.assertEqual(self.get('/confirmation', second).location, '/track')
        form = {'reference': reference, 'tracking': 'bad', 'csrf': self.token('/track', client=second)}
        self.assertIn(b'did not match', self.post('/track', form, second).data)
        self.assertNotIn(b'Test shopper', self.post('/track', {**form, 'tracking': tracking}, second).data)
        valid = self.post('/track', {**form, 'tracking': tracking}, second)
        self.assertIn(b'Submitted', valid.data)
        self.assertEqual(self.post('/bag/add', {'design': 'DgUCJYjkyoT'}).status_code, 400)
        replay = app.test_client()
        replay.set_cookie('ayavi_session', cookie)
        self.assertEqual(self.post('/checkout', data, replay).status_code, 303)
        self.assertIn(reference.encode(), self.get('/confirmation', replay).data)

    def test_account_history_delivery_and_isolation(self):
        self.assertEqual(self.signup().status_code, 303)
        self.assertEqual(self.add(code='Df909jZE3UU', slug='sevvanam').status_code, 303)
        self.assertEqual(self.submit()[0].status_code, 303)
        profile = self.get('/profile').data
        self.assertIn(b'Chennai', profile)
        self.assertIn(b'Sevvanam', profile)
        visitor = app.test_client()
        self.assertNotEqual(self.get('/profile', visitor).status_code, 200)
        self.assertEqual(self.post('/studio-admin/requests/unknown', {'csrf': self.token('/profile'), 'status': 'Confirmed'}).status_code, 404)

    def test_support_and_newsletter_consent(self):
        email = f'{secrets.token_hex(4)}@example.test'
        csrf = self.token('/support')
        self.assertEqual(self.post('/support', {'csrf': csrf, 'email': email, 'action': 'subscribe'}).status_code, 400)
        self.assertEqual(self.post('/support', {'csrf': csrf, 'email': email, 'action': 'subscribe', 'consent': 'yes'}).status_code, 303)
        self.assertEqual(self.post('/support', {'csrf': csrf, 'email': email, 'action': 'contact', 'name': 'Test', 'message': 'Fit help'}).status_code, 303)

    def test_studio_updates_requests_and_validates_upload(self):
        self.assertEqual(self.add().status_code, 303)
        self.assertEqual(self.submit()[0].status_code, 303)
        reference = re.search(rb'AY-[A-F0-9]{12}', self.get('/confirmation').data)[0].decode()
        admin = app.test_client()
        setup = '/studio-admin/setup'
        status = self.post(setup, {'csrf': self.token(setup, client=admin),
                                      'code': (PRIVATE / 'admin-setup-code.txt').read_text(),
                                      'name': 'Studio', 'email': 'studio@example.test', 'password': self.password}, admin)
        self.assertEqual(status.status_code, 303)
        self.assertEqual(self.get(setup, admin).status_code, 404)
        self.assertIn(reference.encode(), self.get('/studio-admin', admin).data)
        csrf = self.token('/studio-admin', client=admin)
        self.assertEqual(self.post(f'/studio-admin/requests/{reference}', {'csrf': csrf, 'status': 'Under review'}, admin).status_code, 303)
        self.assertIn(b'Under review', self.get('/confirmation').data)
        bad = {'csrf': csrf, 'design': 'DgUCJYjkyoT', 'alt': 'Test', 'photo': (io.BytesIO(b'<svg/>'), 'x.svg')}
        self.assertEqual(self.post('/studio-admin/photos', bad, admin).status_code, 400)
        image = io.BytesIO()
        Image.new('RGB', (40, 32), 'white').save(image, 'PNG')
        image.seek(0)
        good = {**bad, 'photo': (image, 'x.png')}
        self.assertEqual(self.post('/studio-admin/photos', good, admin).status_code, 303)
        data = json.loads(self.get('/instagram.js').get_data(as_text=True).removeprefix('const instagramPosts = ').removesuffix(';'))
        path = data[0]['images'][-1][0]
        self.assertEqual(self.get(path).mimetype, 'image/webp')

    def test_no_private_files_or_open_redirect(self):
        self.assertEqual(self.get('/server.py').status_code, 404)
        self.assertEqual(self.get('/.env').status_code, 404)
        self.assertEqual(self.get('/assets/../server.py').status_code, 404)
        headers = self.get('/profile').headers
        self.assertIn("object-src 'none'", headers['Content-Security-Policy'])
        self.assertEqual(headers['X-Content-Type-Options'], 'nosniff')


if __name__ == '__main__':
    unittest.main()
