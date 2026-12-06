import hashlib
import hmac
import io
import json
import os
import re
import secrets
import sqlite3
import time
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode

from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.security import check_password_hash, generate_password_hash

import cms
from catalog import PRODUCT_SIZES, PRODUCTS, REQUEST_SIZES

ROOT = Path(__file__).resolve().parent
CATALOG_ONLY = os.environ.get('AYAVI_CATALOG_ONLY') == '1'
ON_VERCEL = os.environ.get('VERCEL') == '1'
DATABASE_URL = '' if CATALOG_ONLY else os.environ.get('AYAVI_DATABASE_URL', '')
if DATABASE_URL:
    from database import IntegrityError, PostgresDatabase
    if len(os.environ.get('AYAVI_SECRET_KEY', '')) < 32:
        raise RuntimeError('Persistent deployments require AYAVI_SECRET_KEY.')
else:
    IntegrityError = sqlite3.IntegrityError
PRIVATE = Path(os.environ.get('AYAVI_DATA', ROOT.parent / '.ayavi-private'))
PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)

def private_secret(filename):
    path = PRIVATE / filename
    try:
        with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as file:
            file.write(secrets.token_urlsafe(48))
    except FileExistsError:
        pass
    return path.read_text().strip()

app = Flask(__name__, static_folder=None, template_folder='.')
app.config.update(
    SECRET_KEY=os.environ.get('AYAVI_SECRET_KEY') or private_secret('session-key'),
    SESSION_COOKIE_NAME='ayavi_session',
    SESSION_COOKIE_SECURE=os.environ.get('AYAVI_LOCAL_HTTP') != '1',
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_REFRESH_EACH_REQUEST=False,
    PERMANENT_SESSION_LIFETIME=8 * 60 * 60,
    MAX_CONTENT_LENGTH=(4 if ON_VERCEL else 10) * 1024 * 1024,
    MAX_UPLOAD_FILE_MB=3 if ON_VERCEL else 8,
)
DESIGNS = {**{code: product['name'] for code, product in PRODUCTS.items()}, 'custom': 'Custom piece'}
SIZES = REQUEST_SIZES
STATES = ('Submitted', 'Under review', 'Confirmed', 'In production', 'Dispatched', 'Closed')
SHOP_FILTERS = ('q', 'category', 'color', 'size', 'sort', 'collection', 'fabric', 'availability', 'min_price', 'max_price')
DUMMY_PASSWORD = generate_password_hash(secrets.token_urlsafe(32))
BASE_POSTS = json.loads((ROOT / 'instagram.js').read_text().removeprefix('const instagramPosts = ').strip().removesuffix(';'))
PRODUCT_GALLERY = json.loads((ROOT / 'assets/catalog/product-gallery.json').read_text())
MAX_PHOTO_PIXELS = 24_000_000
Image.MAX_IMAGE_PIXELS = MAX_PHOTO_PIXELS
PUBLIC_URL = os.environ.get('AYAVI_PUBLIC_URL', '').rstrip('/')
if PUBLIC_URL and not re.fullmatch(r'https://[a-zA-Z0-9.-]+(?::[0-9]+)?', PUBLIC_URL):
    raise RuntimeError('AYAVI_PUBLIC_URL must be an HTTPS origin.')
INDEXING_APPROVED = bool(PUBLIC_URL and os.environ.get('AYAVI_INDEXING_ENABLED') == '1'
                         and (not ON_VERCEL or os.environ.get('VERCEL_ENV') == 'production'))


def indexing_enabled():
    return INDEXING_APPROVED and not CATALOG_ONLY


def db():
    if 'database' not in g:
        if DATABASE_URL:
            g.database = PostgresDatabase(DATABASE_URL)
        else:
            g.database = sqlite3.connect(PRIVATE / 'ayavi.sqlite3', timeout=10)
            g.database.row_factory = sqlite3.Row
            g.database.execute('PRAGMA foreign_keys = ON')
    return g.database

@app.teardown_appcontext
def close_db(error):
    if 'database' in g:
        g.database.close()

def initialize_database():
    if DATABASE_URL and db().execute("SELECT to_regclass('cms_media_variants') IS NOT NULL AND to_regclass('cms_restock_interest') IS NOT NULL").fetchone()[0] and db().execute(
            "SELECT 1 FROM cms_settings WHERE stage='live'").fetchone():
        cms.append_original_products(app, db(), PRODUCTS, BASE_POSTS, PRODUCT_SIZES)
        return
    db().executescript("""
        PRAGMA journal_mode = WAL;
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'customer' CHECK(role IN ('customer','admin')),
            version INTEGER NOT NULL DEFAULT 0
        );
        CREATE UNIQUE INDEX IF NOT EXISTS one_admin ON users(role) WHERE role = 'admin';
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY, reference TEXT NOT NULL UNIQUE, user_id INTEGER NOT NULL REFERENCES users(id),
            design TEXT NOT NULL, size TEXT NOT NULL, notes TEXT NOT NULL, city TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Submitted', created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            idempotency_key TEXT NOT NULL, UNIQUE(user_id, idempotency_key)
        );
        CREATE TABLE IF NOT EXISTS photos (
            id TEXT PRIMARY KEY, design TEXT NOT NULL, alt TEXT NOT NULL, width INTEGER NOT NULL,
            height INTEGER NOT NULL, data BLOB NOT NULL
        );
        CREATE TABLE IF NOT EXISTS rate_limits (
            key TEXT PRIMARY KEY, bucket INTEGER NOT NULL, attempts INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS shopping_requests (
            reference TEXT PRIMARY KEY, user_id INTEGER REFERENCES users(id), email TEXT NOT NULL,
            name TEXT NOT NULL, city TEXT NOT NULL, postcode TEXT NOT NULL, notes TEXT NOT NULL,
            items TEXT NOT NULL, tracking_hash TEXT NOT NULL, nonce TEXT NOT NULL UNIQUE,
            status TEXT NOT NULL DEFAULT 'Submitted', created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS saved_delivery (
            user_id INTEGER PRIMARY KEY REFERENCES users(id), city TEXT NOT NULL, postcode TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS wishlist (
            user_id INTEGER NOT NULL REFERENCES users(id), code TEXT NOT NULL, PRIMARY KEY(user_id, code)
        );
        CREATE TABLE IF NOT EXISTS support_messages (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
            message TEXT NOT NULL, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            resolved INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS subscribers (
            email TEXT PRIMARY KEY, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
            expires INTEGER NOT NULL
        );
    """)
    if not (CATALOG_ONLY or DATABASE_URL) and not db().execute("SELECT 1 FROM users WHERE role='admin'").fetchone():
        private_secret('admin-setup-code.txt')
    cms.seed_catalog(app, db(), PRODUCTS, BASE_POSTS, PRODUCT_SIZES)


database_initialized = False

@app.before_request
def load_user():
    global database_initialized
    g.user = None
    if DATABASE_URL and not database_initialized and request.endpoint not in ('assets', 'public_file', 'robots'):
        initialize_database()
        database_initialized = True
    if CATALOG_ONLY:
        catalog_endpoints = {
            'home', 'shop', 'piece_page', 'assets', 'lookbook_data', 'robots', 'sitemap',
            'support', 'size_guide', 'cms.public_collection', 'cms.public_information', 'cms.prepare_enquiry',
        }
        public_files = {'style.css', 'app.js', 'shop.js', 'photo-viewer.js', 'instagram-enquiry.js', 'navigation.js'}
        if request.method not in ('GET', 'HEAD') or not (
            request.endpoint in catalog_endpoints
            or request.endpoint == 'public_file' and request.view_args.get('name') in public_files
        ):
            abort(404)
        return
    if request.endpoint in ('assets', 'public_file'):
        return
    if session.get('sid'):
        user = db().execute("""
            SELECT users.* FROM sessions JOIN users ON users.id=sessions.user_id
            WHERE sessions.token_hash=? AND sessions.expires>?
        """, (session_hash(), int(time.time()))).fetchone()
        if user and user['version'] == session.get('version'):
            g.user = user
        else:
            session.clear()
    if request.method == 'POST':
        token = session.get('csrf', '')
        supplied = request.form.get('csrf', '')
        if not token or not hmac.compare_digest(token.encode(), supplied.encode()):
            abort(400, 'This form has expired. Reload the page and try again.')

@app.after_request
def protect(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    if PUBLIC_URL:
        response.headers['Strict-Transport-Security'] = 'max-age=31536000'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
        "object-src 'none'; frame-ancestors 'self'; base-uri 'none'; form-action 'self'"
    )
    indexable = request.endpoint in ('home', 'piece_page', 'shop', 'sitemap', 'robots', 'support', 'size_guide', 'cms.public_collection')
    if request.endpoint == 'cms.public_information':
        indexable = request.view_args.get('policy') in (None, 'shipping', 'returns', 'privacy', 'terms')
    if not indexing_enabled() or not indexable or request.method not in ('GET', 'HEAD') or response.status_code >= 400:
        response.headers['X-Robots-Tag'] = 'noindex, nofollow'
    if request.path.startswith('/admin'):
        response.headers['Content-Security-Policy'] = response.headers['Content-Security-Policy'].replace("img-src 'self' data:", "img-src 'self' data: blob:")
    if request.endpoint in ('public_file', 'assets'):
        static_asset = request.endpoint == 'assets'
        name = ('assets/' if static_asset else '') + request.view_args['name']
        revision = request.args.get('v', '')
        if response.status_code in (200, 304) and re.fullmatch(r'[0-9a-f]{12}', revision) and revision == asset_revision(name):
            response.headers['Cache-Control'] = 'public, max-age=31536000, immutable'
        elif not static_asset:
            response.headers['Cache-Control'] = 'public, max-age=3600, must-revalidate'
    elif CATALOG_ONLY and request.endpoint == 'home' and not request.cookies and not session.modified:
        response.headers['Cache-Control'] = 'public, max-age=0, s-maxage=60, stale-while-revalidate=120'
    elif request.endpoint == 'home' and not g.user and not request.cookies and not session.modified:
        response.headers['Cache-Control'] = 'no-cache'
    elif not request.path.startswith(('/assets/', '/media/', '/catalog-media/')):
        response.headers['Cache-Control'] = 'no-store'
    return response

@app.context_processor
def template_values():
    if not CATALOG_ONLY and 'csrf' not in session and request.endpoint != 'home':
        session['csrf'] = secrets.token_urlsafe(32)
    return {'csrf': session.get('csrf'), 'designs': display_titles(), 'sizes': SIZES, 'states': STATES,
            'store': cms.site_content(), 'money': cms.money, 'price_input': cms.price_input, 'asset_url': asset_url,
            'public_url': PUBLIC_URL if indexing_enabled() else '', 'catalog_only': CATALOG_ONLY,
            'upload_file_mb': app.config['MAX_UPLOAD_FILE_MB'],
            'upload_request_mb': app.config['MAX_CONTENT_LENGTH'] // (1024 * 1024),
            'saved_count': 0 if CATALOG_ONLY else len(saved_codes()),
            'decode_items': json.loads, 'bag_count': sum(row['quantity'] for row in session.get('bag', []))}


@lru_cache(maxsize=512)
def asset_revision(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()[:12]


def asset_url(name):
    return f'/{name}?v={asset_revision(name)}'

def limit(scope, key, maximum):
    bucket = int(time.time() // 900)
    fingerprint = hashlib.sha256(f'{scope}:{key}'.encode()).hexdigest()
    conn = db()
    with conn:
        conn.execute('DELETE FROM rate_limits WHERE bucket < ?', (bucket - 1,))
        row = conn.execute("""
            INSERT INTO rate_limits VALUES (?, ?, 1)
            ON CONFLICT(key) DO UPDATE SET attempts=CASE WHEN rate_limits.bucket=excluded.bucket THEN rate_limits.attempts+1 ELSE 1 END,
            bucket=excluded.bucket RETURNING attempts
        """, (fingerprint, bucket)).fetchone()
    if row['attempts'] > maximum:
        abort(429, 'Too many attempts. Please try again later.')

def field(name, maximum, required=True):
    value = request.form.get(name, '').strip()
    if len(value) > maximum or (required and not value):
        abort(400, f'Check the {name.replace("_", " ")} field and try again.')
    return value

def email_field():
    email = field('email', 254).lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
        abort(400, 'Enter a valid email address.')
    return email

def new_password():
    password = request.form.get('password', '')
    if not 12 <= len(password) <= 128:
        abort(400, 'Use a password with 12 to 128 characters.')
    return password

def session_hash():
    return hashlib.sha256(session.get('sid', '').encode()).hexdigest()

def revoke_session():
    if session.get('sid'):
        with db():
            db().execute('DELETE FROM sessions WHERE token_hash=?', (session_hash(),))

def sign_in(user_id, version=0):
    bag = session.get('bag', [])
    favourites = session.get('favourites', [])
    revoke_session()
    session.clear()
    session.permanent = True
    if bag:
        session['bag'] = bag
    if favourites:
        with db():
            db().executemany('INSERT INTO wishlist VALUES (?,?) ON CONFLICT DO NOTHING',
                             [(user_id, code) for code in favourites if code in cms.products()])
    session.update(sid=secrets.token_urlsafe(32), version=version, csrf=secrets.token_urlsafe(32))
    now = int(time.time())
    with db():
        db().execute('DELETE FROM sessions WHERE expires<=?', (now,))
        db().execute('INSERT INTO sessions VALUES (?,?,?)',
                     (session_hash(), user_id, now + 8 * 60 * 60))

def after_sign_in():
    if request.form.get('next') == 'checkout':
        return url_for('checkout')
    return url_for('order_page', design=request.form.get('design', '')) if request.form.get('next') == 'order' else url_for('profile')

def render_account(title, view, **values):
    return render_template('account.html', title=title, view=view, **values)

def admin_only():
    if not g.user or g.user['role'] != 'admin':
        abort(404)

def admin_exists():
    return db().execute("SELECT 1 FROM users WHERE role='admin'").fetchone()

def display_titles():
    rows = db().execute("""
        SELECT code,name FROM cms_product_revisions WHERE stage='draft'
        UNION ALL SELECT code,name FROM cms_product_revisions WHERE stage='live'
    """)
    return {**DESIGNS, **{row['code']: row['name'] for row in rows}}


def gallery_variants(photos):
    return {**PRODUCT_GALLERY['photos'], **cms.responsive_media(photo[0] for photo in photos)}


def card_photos(products):
    return [photo for product in products for photo in product['images'][:2]]


def render_home(stage='live'):
    site = cms.site_content(stage)
    catalog = cms.products(stage)
    featured = [catalog[code] for code in site['featured_products'] if code in catalog]
    if not featured and site['featured_collection']:
        featured = [item for item in catalog.values()
                    if any(row['slug'] == site['featured_collection'] for row in item['collections'])]
    if not featured:
        featured = [item for item in catalog.values() if item['featured']] or list(catalog.values())
    hero = next(section for section in site['sections'] if section['key'] == 'hero')
    configured = [image for image in [hero['image'], *hero['campaign_images']] if image]
    portraits = {'DgUCJYjkyoT': '03', 'Df909jZE3UU': '06', 'Dfv5y0ak-ak': '09'}
    campaign = {image[0]: image for image in configured}
    if not campaign:
        for item in (product for product in featured if product['images']):
            code, images = item['code'], item['images']
            by_path = {image[0]: image for image in images}
            portrait_id = portraits.get(code, '01')
            portrait = by_path.get(f'/assets/instagram/{code}-{portrait_id}.webp', images[0])
            campaign[portrait[0]] = portrait
    campaign_names = {photo[0]: item['name'] for item in catalog.values() for photo in item['images']}
    campaign_positions = {
        '/assets/instagram/DgUCJYjkyoT-03.webp': ('upper', 'upper'),
        '/assets/instagram/Df909jZE3UU-06.webp': ('center', 'center'),
        '/assets/instagram/Dfv5y0ak-ak-09.webp': ('top', 'upper'),
    }
    frames = []
    for photo in campaign.values():
        path = photo[0]
        settings = hero['campaign_settings'].get(path, {})
        desktop, mobile = campaign_positions.get(path, ('', ''))
        frames.append({'image': photo, 'caption': settings.get('caption') or campaign_names.get(path),
                       'desktop': settings.get('desktop') or desktop, 'mobile': settings.get('mobile') or mobile})
    fabrics = []
    for name in ('Kota', 'Tussar', 'Chanderi'):
        item = next((item for item in catalog.values() if name.lower() in item['fabric'].lower().split() and item['images']), None)
        if not item:
            continue
        known = {image[0]: image for image in item['images']}
        crop = PRODUCT_GALLERY['fabric'].get(item['code'])
        if not crop or crop['source'] not in known:
            crop = next((detail for detail in PRODUCT_GALLERY['details'].get(item['code'], [])
                         if detail['source'] in known), None)
        styling = item['images'][min(4, len(item['images']) - 1)]
        fabrics.append((name, item, styling, crop))
    collection = [product for product in featured if product['images']][:3]
    vanam = catalog.get('DgmFlECiJk4')
    if vanam and vanam['images']:
        collection = [vanam, *[product for product in collection if product['code'] != vanam['code']]][:3]
        own_photos = {image[0] for image in vanam['images']}
        detail = PRODUCT_GALLERY['fabric'].get(vanam['code'])
        if not detail or detail['source'] not in own_photos:
            detail = next((crop for crop in PRODUCT_GALLERY['details'].get(vanam['code'], [])
                           if crop['source'] in own_photos), None)
        styling = next((image for image in vanam['images'] if image[0] == '/assets/instagram/DgmFlECiJk4-10.webp'), vanam['images'][0])
        fabrics.append(('Vanam', vanam, styling, detail))
    photos = [section['image'] for section in site['sections'] if section['image']] + card_photos(collection)
    photos.extend(campaign.values())
    photos.extend(styling for _, _, styling, _ in fabrics)
    story_photo = None
    if fabrics:
        story_images = fabrics[0][1]['images']
        story_photo = story_images[5] if len(story_images) > 5 else story_images[2] if len(story_images) > 2 else None
        if story_photo:
            photos.append(story_photo)
    variants = gallery_variants(photos)
    campaign_variants = {}
    for path, width, _, _ in campaign.values():
        smaller = [(url, size) for url, size in variants.get(path, {}).get('webp', []) if size < width]
        campaign_variants[path] = {'webp': [*smaller, (path, width)], 'avif': variants.get(path, {}).get('avif', [])}
    return render_template('index.html', store=site, featured=collection, campaign=frames, fabrics=fabrics,
                           story_photo=story_photo, gallery_variants=variants, campaign_variants=campaign_variants,
                           preview=stage == 'draft')


@app.get('/')
@app.get('/index.html')
def home():
    return render_home()


@app.get('/assets/<path:name>')
def assets(name):
    return send_from_directory(ROOT / 'assets', name, max_age=86400)

@app.get('/<any("style.css","app.js","collection.js","order.js","shop.js","photo-viewer.js","admin-cms.js","instagram-enquiry.js","navigation.js"):name>')
def public_file(name):
    return send_from_directory(ROOT, name)

def lookbook_posts():
    return [{'path': f'p/{item["code"]}', 'type': 'Photo', 'images': item['images'], 'source': item['source']}
            for item in cms.products().values()]


@app.get('/instagram.js')
def lookbook_data():
    payload = json.dumps(lookbook_posts()).replace('<', '\\u003c')
    return app.response_class(f'const instagramPosts = {payload};', mimetype='application/javascript')

@app.get('/media/<photo_id>.webp')
def media(photo_id):
    photo = db().execute('SELECT data FROM photos WHERE id=?', (photo_id,)).fetchone()
    if not photo:
        abort(404)
    return app.response_class(photo['data'], mimetype='image/webp', headers={'Cache-Control': 'public, max-age=86400'})

@app.route('/sign-in', methods=['GET', 'POST'])
@app.route('/studio-admin/sign-in', methods=['GET', 'POST'])
def login():
    admin = request.path.startswith('/studio-admin/')
    title = 'Studio sign in' if admin else 'Sign in'
    if g.user and g.user['role'] == ('admin' if admin else 'customer'):
        return redirect(url_for('cms.dashboard' if admin else 'profile'))
    if request.method == 'POST':
        limit('login-network', request.remote_addr, 60)
        email = email_field()
        limit('login-email', email, 10)
        password = request.form.get('password', '')
        user = db().execute('SELECT * FROM users WHERE email=? AND role=?',
                            (email, 'admin' if admin else 'customer')).fetchone()
        if len(password) <= 128 and check_password_hash(user['password'] if user else DUMMY_PASSWORD, password) and user:
            sign_in(user['id'], user['version'])
            return redirect(url_for('cms.dashboard') if admin else after_sign_in(), code=303)
        flash('Email or password did not match.')
    return render_account(title, 'login', admin=admin)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if g.user:
        return redirect(url_for('profile'))
    if request.method == 'POST':
        limit('register', request.remote_addr, 18)
        name, email, password = field('name', 100), email_field(), new_password()
        try:
            with db():
                user = db().execute('INSERT INTO users(name,email,password) VALUES (?,?,?) RETURNING id',
                                    (name, email, generate_password_hash(password))).fetchone()
        except IntegrityError:
            flash('Could not create an account with that email. Try signing in.')
        else:
            sign_in(user['id'])
            return redirect(after_sign_in(), code=303)
    return render_account('Create your account', 'register')

@app.post('/sign-out')
def logout():
    revoke_session()
    session.clear()
    return redirect(url_for('home'), code=303)

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if not g.user:
        return redirect(url_for('login_public'))
    if request.method == 'POST':
        name = field('name', 100)
        password = request.form.get('password', '')
        if password:
            limit('password-change', g.user['id'], 10)
            current = request.form.get('current_password', '')
            if len(current) > 128 or not check_password_hash(g.user['password'], current):
                flash('Current password did not match.')
                return redirect(url_for('profile'), code=303)
            with db():
                changed = db().execute("""
                    UPDATE users SET name=?,password=?,version=version+1 WHERE id=? AND version=?
                """, (name, generate_password_hash(new_password()), g.user['id'], g.user['version'])).rowcount
                if changed:
                    db().execute('DELETE FROM sessions WHERE user_id=?', (g.user['id'],))
            if not changed:
                session.clear()
                return redirect(url_for('login_public'), code=303)
            sign_in(g.user['id'], g.user['version'] + 1)
        else:
            with db():
                db().execute('UPDATE users SET name=? WHERE id=?', (name, g.user['id']))
        flash('Profile saved.')
        return redirect(url_for('profile'), code=303)
    rows = db().execute('SELECT * FROM orders WHERE user_id=? ORDER BY id DESC', (g.user['id'],)).fetchall()
    batches = db().execute('SELECT reference,status,created,items FROM shopping_requests WHERE user_id=? ORDER BY created DESC',
                           (g.user['id'],)).fetchall()
    delivery = db().execute('SELECT city,postcode FROM saved_delivery WHERE user_id=?', (g.user['id'],)).fetchone()
    return render_account('Your profile', 'profile', orders=rows, batches=batches, delivery=delivery)

app.add_url_rule('/sign-in', endpoint='login_public', build_only=True)


def breadcrumbs(*pages):
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': position, 'name': title, 'item': PUBLIC_URL + path}
        for position, (title, path) in enumerate(pages, 1)
    ]}


def product_metadata(product, store):
    uri = PUBLIC_URL + url_for('piece_page', slug=product['slug'])
    item = {'@context': 'https://schema.org', '@type': 'Product', 'name': product['name'], 'url': uri,
            'description': product['seo_description'] or product['description'],
            'brand': {'@type': 'Brand', 'name': store['brand']},
            'image': [PUBLIC_URL + image[0] for image in product['images']],
            'color': product['color'], 'category': product['category']}
    variants = product['variants']
    if len(variants) == 1:
        item['sku'] = variants[0]['sku']
    price = product['sale_cents'] if product['sale_cents'] is not None else product['price_cents']
    availability = {'Available': 'InStock', 'Sold out': 'OutOfStock'}.get(product['availability'])
    if price is not None and availability and store['currency'] in cms.CURRENCIES:
        item['offers'] = {'@type': 'Offer', 'url': uri, 'price': cms.price_input(price), 'priceCurrency': store['currency'],
                         'availability': f'https://schema.org/{availability}'}
    return item

def present_collection_piece(product):
    images = product['images']
    if not images or images[0][0] != '/assets/instagram/Dfv5y0ak-ak-01.webp':
        return product
    front = next((image for image in images if image[0] == '/assets/instagram/Dfv5y0ak-ak-09.webp'), None)
    return {**product, 'images': [front, *[image for image in images if image != front]]} if front else product


def render_product(product, preview=False):
    if not preview:
        product = present_collection_piece(product)
    store = cms.site_content('draft' if preview else 'live')
    images = list({image[0]: image for image in product['images']}.values())
    originals = {image[0] for image in images}
    detail_crops = [crop for crop in PRODUCT_GALLERY['details'].get(product['code'], []) if crop['source'] in originals]
    related = [item for item in cms.products().values() if item['code'] != product['code']][:3]
    return render_template('piece.html', code=product['code'], name=product['name'], fabric=product['fabric'],
                           images=images, gallery_variants=gallery_variants(images + card_photos(related)), detail_crops=detail_crops,
                           product=product, preview=preview,
                           enquiry_nonce=secrets.token_urlsafe(24),
                           store=store, can_enquire=cms.enquiry_is_open(product, store),
                           structured_product=product_metadata(product, store) if indexing_enabled() and not preview else None,
                           breadcrumb_data=breadcrumbs(('Home', '/'), ('Collection', '/shop'),
                                                       (product['name'], url_for('piece_page', slug=product['slug']))),
                           saved=product['code'] in saved_codes(),
                           related=related)


@app.get('/pieces/<slug>')
def piece_page(slug):
    product = next((item for item in cms.products().values() if item['slug'] == slug), None)
    if not product:
        abort(404)
    return render_product(product)


@app.get('/size-guide')
def size_guide():
    return render_template('size-guide.html')


@app.post('/pieces/<slug>/restock')
def restock_interest(slug):
    product = next((item for item in cms.products().values() if item['slug'] == slug), None)
    if not product or product['availability'] != 'Sold out' or not cms.enquiry_is_open(product, cms.site_content()):
        abort(404)
    limit('restock-network', request.remote_addr, 30)
    email = email_field()
    limit('restock-email', email, 10)
    if request.form.get('consent') != 'yes':
        abort(400, 'Confirm that the studio can contact you about this restock.')
    with db():
        db().execute('INSERT INTO cms_restock_interest(code,email) VALUES (?,?) ON CONFLICT(code,email) DO NOTHING',
                     (product['code'], email))
    flash('Your restock interest is recorded. The studio can contact you if the piece returns.')
    return redirect(url_for('piece_page', slug=slug, restock='recorded') + '#restock-interest', code=303)


def requestable_products():
    store = cms.site_content()
    return {code: item for code, item in cms.products().items() if cms.enquiry_is_open(item, store)}


@app.route('/order.html', methods=['GET', 'POST'])
def order_page():
    catalog = requestable_products()
    if request.method == 'POST':
        if not cms.site_content()['store_open']:
            abort(403)
        if not g.user or g.user['role'] != 'customer':
            abort(403)
        limit('order', g.user['id'], 20)
        design, size = field('piece', 32), field('size', 32)
        if (design != 'custom' and design not in catalog) or size not in SIZES:
            abort(400, 'Choose a valid design and size.')
        key = field('submission', 64)
        if not re.fullmatch(r'[A-Za-z0-9_-]{30,64}', key):
            abort(400)
        with db():
            db().execute("""
                INSERT INTO orders(reference,user_id,design,size,notes,city,idempotency_key)
                VALUES (?,?,?,?,?,?,?) ON CONFLICT(user_id,idempotency_key) DO NOTHING
            """, (secrets.token_hex(6).upper(), g.user['id'], design, size, field('notes', 500, False), field('city', 100), key))
        flash('Your order request was submitted to AYAVI.')
        return redirect(url_for('profile') + '#orders', code=303)
    picked = request.args.get('design', '')
    pieces = {item['slug']: (item['code'], item['fabric']) for item in catalog.values()}
    selected = picked if picked in catalog or picked == 'custom' else next(iter(catalog), 'custom')
    variants = gallery_variants(card_photos(catalog.values()))
    order_photos = {}
    for code, product in catalog.items():
        images = product['images']
        if not images:
            continue
        crop = PRODUCT_GALLERY['order'].get(code)
        if crop and any(image[0] == crop['source'] for image in images):
            photo = [crop['webp'][0][0], crop['width'], crop['height'], crop['caption']]
            order_photos[code] = (photo, crop)
        else:
            order_photos[code] = (images[0], variants.get(images[0][0]))
    return render_template('order.html', submission=secrets.token_urlsafe(24), selected=selected, pieces=pieces,
                           order_photos=order_photos)


@app.route('/studio-admin/setup', methods=['GET', 'POST'])
def setup_admin():
    if admin_exists():
        abort(404)
    expected = os.environ.get('AYAVI_ADMIN_SETUP_CODE', '') if DATABASE_URL else private_secret('admin-setup-code.txt')
    if len(expected) < 32:
        abort(404)
    if request.method == 'POST':
        limit('admin-setup', request.remote_addr, 10)
        code = field('code', 100)
        if not hmac.compare_digest(code.encode(), expected.encode()):
            abort(403, 'Setup code did not match.')
        conn = db()
        with conn:
            conn.execute('BEGIN IMMEDIATE')
            if admin_exists():
                abort(404)
            try:
                user = conn.execute("INSERT INTO users(name,email,password,role) VALUES (?,?,?,'admin') RETURNING id",
                                    (field('name', 100), email_field(), generate_password_hash(new_password()))).fetchone()
            except IntegrityError:
                abort(400, 'Use a separate email address for the studio account.')
        (PRIVATE / 'admin-setup-code.txt').unlink(missing_ok=True)
        sign_in(user['id'])
        return redirect(url_for('cms.dashboard'), code=303)
    return render_account('Set up the studio account', 'setup')

@app.get('/studio-admin')
def admin_dashboard():
    admin_only()
    rows = db().execute("""
        SELECT orders.*,users.name,users.email FROM orders
        JOIN users ON users.id=orders.user_id ORDER BY orders.id DESC
    """).fetchall()
    photos = db().execute('SELECT id,design,alt FROM photos ORDER BY ' + ('id' if DATABASE_URL else 'rowid') + ' DESC').fetchall()
    batches = db().execute('SELECT * FROM shopping_requests ORDER BY created DESC').fetchall()
    messages = db().execute('SELECT * FROM support_messages WHERE resolved=0 ORDER BY id DESC').fetchall()
    subscribers = db().execute('SELECT email,created FROM subscribers ORDER BY created DESC').fetchall()
    return render_account('Studio dashboard', 'admin', orders=rows, photos=photos, batches=batches,
                          messages=messages, subscribers=subscribers)

@app.post('/studio-admin/orders/<int:order_id>')
def update_order(order_id):
    admin_only()
    state = field('status', 32)
    if state not in STATES:
        abort(400)
    with db():
        changed = db().execute('UPDATE orders SET status=? WHERE id=?', (state, order_id)).rowcount
    if not changed:
        abort(404)
    flash('Order status updated.')
    return redirect(url_for('admin_dashboard'), code=303)

@app.post('/studio-admin/photos')
def upload_photo():
    admin_only()
    limit('upload', g.user['id'], 30)
    design, alt = field('design', 32), field('alt', 160)
    upload = request.files.get('photo')
    if design not in cms.products() or not upload:
        abort(400, 'Choose a design and an image file.')
    try:
        with Image.open(upload.stream, formats=('JPEG', 'PNG', 'WEBP')) as source:
            if source.width * source.height > MAX_PHOTO_PIXELS:
                abort(400, 'Use an image smaller than 24 megapixels.')
            image = ImageOps.exif_transpose(source).convert('RGB')
            image.thumbnail((1440, 1440))
            encoded = io.BytesIO()
            image.save(encoded, 'WEBP', quality=88)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError):
        abort(400, 'Upload a valid JPG, PNG, or WebP image.')
    with db():
        media_id = secrets.token_hex(16)
        db().execute('INSERT INTO cms_library VALUES (?,?,?,?,NULL,?,?,?,?)',
                     (media_id, alt, alt, 'Studio uploads', encoded.getvalue(), 'image/webp', image.width, image.height))
        rows = db().execute('SELECT id FROM cms_product_revisions WHERE code=?', (design,)).fetchall()
        for revision in rows:
            position = db().execute('SELECT COALESCE(max(position),-1)+1 FROM cms_gallery WHERE revision_id=?',
                                    (revision['id'],)).fetchone()[0]
            db().execute('INSERT INTO cms_gallery VALUES (?,?,?)', (revision['id'], media_id, position))
        cms.audit('Uploaded media through legacy studio', media_id)
    flash('Photo added to the public lookbook.')
    return redirect(url_for('admin_dashboard') + '#photos', code=303)

def saved_codes():
    if 'saved_codes' not in g:
        g.saved_codes = ({row['code'] for row in db().execute('SELECT code FROM wishlist WHERE user_id=?', (g.user['id'],))}
                         if g.user else set(session.get('favourites', [])))
    return g.saved_codes


@app.get('/shop')
def shop(collection_page=None):
    query = request.args.get('q', '').strip()[:100]
    category = request.args.get('category', '')
    fabric = request.args.get('fabric', '')
    color = request.args.get('color', '')
    size = request.args.get('size', '')
    sort = request.args.get('sort', 'newest')
    availability = request.args.get('availability', '')
    bounds = []
    for key in ('min_price', 'max_price'):
        value = request.args.get(key, '')
        bounds.append(int(Decimal(value) * 100) if re.fullmatch(r'[0-9]{1,7}(?:\.[0-9]{1,2})?', value) else None)
    minimum, maximum = bounds
    catalog = cms.products()
    selected_collection = collection_page['slug'] if collection_page else request.args.get('collection', '')
    advanced_active = bool(category or request.args.get('collection') or availability or minimum is not None or maximum is not None)
    filters_active = bool(query or fabric or color or size or sort == 'name' or advanced_active)
    colors = sorted({item['color'] for item in catalog.values() if item['color']})
    categories = sorted({item['category'] for item in catalog.values() if item['category']})
    def price_matches(item):
        price = item['sale_cents'] if item['sale_cents'] is not None else item['price_cents']
        return ((minimum is None or price is not None and price >= minimum)
                and (maximum is None or price is not None and price <= maximum))
    results = [
        item for item in catalog.values()
        if (not query or all(word in ' '.join((item['name'], item['fabric'], item['color'], item['description'])).casefold()
                             for word in query.casefold().split()))
        and (not category or item['category'] == category)
        and (not fabric or item['fabric'] == fabric)
        and (not color or item['color'] == color)
        and (not size or any(variant['size'] == size and (item['availability'] != 'Available' or (variant['stock'] or 0) > 0)
                             for variant in item['variants']))
        and (not availability or item['availability'] == availability)
        and price_matches(item)
        and (not selected_collection or any(row['slug'] == selected_collection for row in item['collections']))
    ]
    if sort == 'name':
        results.sort(key=lambda item: item['name'])
    else:
        results.sort(key=lambda item: item['post_date'], reverse=True)
    results = [present_collection_piece(item) for item in results]
    shop_path = url_for('cms.public_collection', slug=selected_collection) if collection_page else url_for('shop')
    trail = [('Home', '/'), ('Collection', '/shop')]
    if collection_page:
        trail.append((collection_page['name'], shop_path))
    fabrics = sorted({item['fabric'] for item in catalog.values() if item['fabric']})
    chip_args = {key: request.args[key] for key in SHOP_FILTERS if key != 'fabric' and request.args.get(key)}
    shop_endpoint = 'cms.public_collection' if collection_page else 'shop'
    if collection_page:
        chip_args['slug'] = selected_collection
    fabric_links = [(name, url_for(shop_endpoint, **chip_args, **({'fabric': name} if name else {})))
                    for name in ['', *fabrics]]
    return render_template('shop.html', products=results, all_products=catalog.values(), colors=colors,
                           collection_page=collection_page, shop_path=shop_path, breadcrumb_data=breadcrumbs(*trail),
                           availability_states=[state for state in cms.PRODUCT_STATES if any(item['availability'] == state for item in catalog.values())],
                           filter_keys=SHOP_FILTERS, filters_active=filters_active, advanced_active=advanced_active,
                           show_advanced=advanced_active or len(catalog) >= 6,
                           gallery_variants=gallery_variants(card_photos(results)),
                           fabrics=fabrics, fabric_links=fabric_links,
                           has_prices=any(item['price_cents'] is not None for item in catalog.values()),
                           categories=categories, product_sizes=sorted({variant['size'] for item in catalog.values() for variant in item['variants']}), saved=saved_codes(),
                           collections=db().execute('SELECT name,slug FROM cms_collections WHERE visible=1 ORDER BY name').fetchall())


@app.get('/saved')
def saved():
    codes = saved_codes()
    items = [item for code, item in cms.products().items() if code in codes]
    return render_template('shop.html', products=items, saved=codes, wishlist_page=True,
                           gallery_variants=gallery_variants(card_photos(items)))


@app.post('/saved/<code>')
def toggle_saved(code):
    if code not in cms.products():
        abort(404)
    codes = saved_codes()
    if g.user:
        with db():
            if code in codes:
                db().execute('DELETE FROM wishlist WHERE user_id=? AND code=?', (g.user['id'], code))
            else:
                db().execute('INSERT INTO wishlist VALUES (?,?) ON CONFLICT DO NOTHING', (g.user['id'], code))
    else:
        codes.symmetric_difference_update({code})
        session['favourites'] = sorted(codes)
    origin = request.form.get('origin')
    if origin == 'shop':
        filters = {key: request.form[key][:100] for key in SHOP_FILTERS if request.form.get(key)}
        destination = url_for('shop') + ('?' + urlencode(filters) if filters else '')
    elif origin == 'saved':
        destination = url_for('saved')
    else:
        destination = url_for('piece_page', slug=cms.products()[code]['slug'])
    return redirect(destination, code=303)


def bag_items():
    return session.get('bag', [])


def quantity_field(minimum=1):
    raw = field('quantity', 2)
    if not raw.isascii() or not raw.isdecimal() or not minimum <= int(raw) <= 5:
        abort(400, 'Choose a quantity between 1 and 5, or remove the item.')
    return int(raw)


def update_bag(items):
    session['bag'] = items
    session.pop('checkout_nonce', None)


@app.post('/bag/add')
def add_to_bag():
    if not cms.site_content()['store_open']:
        abort(403)
    code, size = field('design', 32), field('size', 32)
    if code not in requestable_products() or size not in SIZES:
        abort(400, 'Select a design and size.')
    quantity = quantity_field()
    items = bag_items()
    existing = next((item for item in items if item['design'] == code and item['size'] == size), None)
    if existing:
        if existing['quantity'] + quantity > 5:
            abort(400, 'Each design and size can have up to five pieces per request.')
        existing['quantity'] += quantity
    elif len(items) < 9:
        items.append({'design': code, 'size': size, 'quantity': quantity})
    else:
        abort(400, 'Keep each request to nine design and size combinations.')
    update_bag(items)
    flash(f"{display_titles()[code]} added to your request bag.")
    return redirect(url_for('bag'), code=303)


@app.route('/bag', methods=['GET', 'POST'])
def bag():
    items = bag_items()
    if request.method == 'POST':
        code, size = field('design', 32), field('size', 32)
        row = next((item for item in items if item['design'] == code and item['size'] == size), None)
        if not row:
            abort(404)
        if request.form.get('action') == 'remove':
            items.remove(row)
        else:
            row['quantity'] = quantity_field()
        update_bag(items)
        return redirect(url_for('bag'), code=303)
    return render_template('shopping.html', view='bag', title='Your request bag', items=items, products=cms.products())


@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if not cms.site_content()['store_open']:
        abort(403)
    if g.user and g.user['role'] != 'customer':
        abort(403)
    items = bag_items()
    if not items:
        return redirect(url_for('bag'))
    if any(item['design'] not in requestable_products() for item in items):
        flash('Remove unavailable designs from the bag before continuing.')
        return redirect(url_for('bag'))
    if 'checkout_nonce' not in session:
        session['checkout_nonce'] = secrets.token_urlsafe(24)
    if request.method == 'POST':
        limit('shopping-request-network', request.remote_addr, 40)
        nonce = field('nonce', 64)
        if nonce != session['checkout_nonce']:
            abort(409)
        email = g.user['email'] if g.user else email_field()
        limit('shopping-request-email', email, 12)
        name = field('name', 100)
        city, postcode = field('city', 100), field('postcode', 20)
        notes = field('notes', 500, False)
        user_id = g.user['id'] if g.user else None
        reference = 'AY-' + secrets.token_hex(6).upper()
        secret_key = app.secret_key.encode() if isinstance(app.secret_key, str) else app.secret_key
        if not secret_key:
            raise RuntimeError('Checkout requires a session signing secret.')
        tracking_code = hmac.new(secret_key, ('tracking:' + nonce).encode(), hashlib.sha256).hexdigest()[:32]
        tracking_hash = hashlib.sha256(tracking_code.encode()).hexdigest()
        with db():
            db().execute("""
                INSERT INTO shopping_requests(reference,user_id,email,name,city,postcode,notes,items,tracking_hash,nonce)
                VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(nonce) DO NOTHING
            """, (reference, user_id, email, name, city, postcode, notes, json.dumps(items), tracking_hash, nonce))
            receipt = db().execute('SELECT reference FROM shopping_requests WHERE nonce=?', (nonce,)).fetchone()
            if receipt is None:
                raise RuntimeError('Checkout did not return a receipt.')
            if user_id and request.form.get('save_delivery') == 'yes':
                store_delivery(user_id, city, postcode)
        update_bag([])
        session['receipt'] = {'reference': receipt['reference'], 'tracking': tracking_code}
        return redirect(url_for('confirmation'), code=303)
    delivery = None
    if g.user:
        delivery = db().execute('SELECT city,postcode FROM saved_delivery WHERE user_id=?', (g.user['id'],)).fetchone()
    return render_template('shopping.html', view='checkout', title='Request checkout', items=items,
                           nonce=session['checkout_nonce'], delivery=delivery)


@app.get('/confirmation')
def confirmation():
    receipt = session.get('receipt')
    if not receipt:
        return redirect(url_for('tracking'))
    row = db().execute('SELECT reference,status,items FROM shopping_requests WHERE reference=?',
                       (receipt['reference'],)).fetchone()
    if not row:
        abort(404)
    return render_template('shopping.html', view='confirmation', title='Request received',
                           receipt=receipt, order=row, items=json.loads(row['items']))


@app.route('/track', methods=['GET', 'POST'])
def tracking():
    result = None
    if request.method == 'POST':
        limit('lookup', request.remote_addr, 50)
        reference, code = field('reference', 40).upper(), field('tracking', 64).lower()
        order = db().execute('SELECT reference,status,items,tracking_hash FROM shopping_requests WHERE reference=?',
                             (reference,)).fetchone()
        expected = order['tracking_hash'] if order else '0' * 64
        if hmac.compare_digest(hashlib.sha256(code.encode()).hexdigest(), expected) and order:
            result = order
        else:
            flash('Those tracking details did not match a request.')
    return render_template('shopping.html', view='track', title='Track a request', order=result,
                           items=json.loads(result['items']) if result else [])


def store_delivery(user_id, city, postcode):
    db().execute("""
        INSERT INTO saved_delivery VALUES (?,?,?) ON CONFLICT(user_id)
        DO UPDATE SET city=excluded.city, postcode=excluded.postcode
    """, (user_id, city, postcode))


@app.post('/profile/delivery')
def profile_delivery():
    if not g.user or g.user['role'] != 'customer':
        abort(403)
    with db():
        if request.form.get('action') == 'remove':
            db().execute('DELETE FROM saved_delivery WHERE user_id=?', (g.user['id'],))
        else:
            store_delivery(g.user['id'], field('city', 100), field('postcode', 20))
    flash('Delivery details updated.')
    return redirect(url_for('profile'), code=303)


@app.route('/support', methods=['GET', 'POST'])
def support():
    if request.method == 'POST':
        limit('support-network', request.remote_addr, 30)
        email = email_field()
        limit('support-email', email, 8)
        action = field('action', 16)
        with db():
            if action == 'subscribe' and request.form.get('consent') == 'yes':
                db().execute('INSERT INTO subscribers(email) VALUES (?) ON CONFLICT DO NOTHING', (email,))
                flash('Your request to receive AYAVI updates was saved.')
            elif action == 'contact':
                db().execute('INSERT INTO support_messages(name,email,message) VALUES (?,?,?)',
                             (field('name', 100), email, field('message', 1500)))
                flash('Your message is in the AYAVI studio inbox.')
            else:
                abort(400, 'Confirm your consent to receive updates.')
        return redirect(url_for('support'), code=303)
    return render_template('shopping.html', view='support', title='Client services')


@app.post('/studio-admin/requests/<reference>')
def update_request(reference):
    admin_only()
    status = field('status', 32)
    if status not in STATES:
        abort(400)
    with db():
        changed = db().execute('UPDATE shopping_requests SET status=? WHERE reference=?', (status, reference)).rowcount
    if not changed:
        abort(404)
    flash('Request status saved.')
    return redirect(url_for('admin_dashboard') + '#shopping-requests', code=303)


@app.post('/studio-admin/messages/<int:message_id>')
def resolve_message(message_id):
    admin_only()
    with db():
        changed = db().execute('UPDATE support_messages SET resolved=1 WHERE id=?', (message_id,)).rowcount
    if not changed:
        abort(404)
    flash('Message marked resolved.')
    return redirect(url_for('admin_dashboard') + '#studio-inbox', code=303)


@app.get('/robots.txt')
def robots():
    private_paths = ('/studio-admin', '/admin', '/profile', '/bag', '/checkout', '/saved', '/track', '/enquire', '/register', '/sign-in')
    rules = 'User-agent: *\nDisallow: /\n'
    if indexing_enabled():
        rules = 'User-agent: *\n' + ''.join(f'Disallow: {path}\n' for path in private_paths) + f'Sitemap: {PUBLIC_URL}/sitemap.xml\n'
    return app.response_class(rules, mimetype='text/plain')


@app.get('/sitemap.xml')
def sitemap():
    if not indexing_enabled():
        abort(404)
    store = cms.site_content()
    paths = ['/', '/shop', '/support', '/size-guide', *(url_for('piece_page', slug=item['slug']) for item in cms.products().values())]
    paths.extend(url_for('cms.public_collection', slug=row['slug']) for row in db().execute(
        'SELECT slug FROM cms_collections WHERE visible=1 ORDER BY slug'))
    if store['about']:
        paths.append('/about')
    paths.extend(url_for('cms.public_information', policy=key) for key in ('shipping', 'returns', 'privacy', 'terms') if store[key])
    xml = '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    xml += ''.join(f'<url><loc>{PUBLIC_URL}{path}</loc></url>' for path in paths) + '</urlset>'
    return app.response_class(xml, mimetype='application/xml')


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(409)
@app.errorhandler(413)
@app.errorhandler(429)
def show_error(error):
    limit_mb = app.config['MAX_CONTENT_LENGTH'] // (1024 * 1024)
    message = f'The upload must be smaller than {limit_mb} MB.' if error.code == 413 else error.description
    return render_account(str(error.code), 'error', error_message=message), error.code

app.extensions.update(ayavi_db=db, ayavi_limit=limit, ayavi_integrity_error=IntegrityError,
                      ayavi_catalog_only=CATALOG_ONLY, ayavi_public_url=PUBLIC_URL,
                      ayavi_postgres=bool(DATABASE_URL),
                      ayavi_render_home=render_home, ayavi_render_product=render_product, ayavi_render_shop=shop)
app.register_blueprint(cms.studio)
if not DATABASE_URL:
    with app.app_context():
        initialize_database()


if __name__ == '__main__':
    from waitress import serve
    serve(app, host='0.0.0.0', port=int(os.environ.get('AYAVI_PORT', '3000')), max_request_body_size=11 * 1024 * 1024)
