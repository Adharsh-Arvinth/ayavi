"""Studio content, revisions, and Instagram enquiries."""

from __future__ import annotations

import csv
import hashlib
import hmac
import io
import json
import re
import secrets
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.datastructures import FileStorage

studio = Blueprint('cms', __name__)
SECTION_LABELS = {
    'hero': 'Campaign', 'lookbook': 'Featured designs', 'fabrics': 'Fabric discovery',
    'story': 'Brand story', 'enquiry': 'Made-to-order enquiries', 'banner': 'Banner',
}
CAMPAIGN_FOCAL_POINTS = {
    '': 'Automatic', 'top': 'Upper edge', 'upper': 'Upper centre', 'center': 'Centre',
    'lower': 'Lower centre', 'left': 'Left', 'right': 'Right',
}
ENQUIRY_STATES = ('New', 'Contacted', 'Converted', 'Closed')
PAYMENT_MODES = ('Instagram', 'Online', 'Hybrid')
PAYMENT_PROVIDERS = ('None', 'Razorpay', 'UPI', 'Other')
CURRENCIES = ('INR', 'USD', 'EUR', 'GBP')
PRODUCT_STATES = ('Available', 'Made to order', 'Available on enquiry', 'Sold out', 'Coming soon')
MAX_PHOTO_PIXELS = 24_000_000

SCHEMA = """
CREATE TABLE IF NOT EXISTS cms_products (
 code TEXT PRIMARY KEY, slug TEXT NOT NULL UNIQUE, archived INTEGER NOT NULL DEFAULT 0
 CHECK (archived IN (0,1)), created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS cms_product_revisions (
 id INTEGER PRIMARY KEY, code TEXT NOT NULL REFERENCES cms_products(code), stage TEXT NOT NULL
 CHECK (stage IN ('draft','live')), name TEXT NOT NULL, description TEXT NOT NULL,
 fabric TEXT NOT NULL, care TEXT NOT NULL, specifications TEXT NOT NULL,
 color TEXT NOT NULL, category TEXT NOT NULL, availability TEXT NOT NULL,
 price_cents INTEGER CHECK(price_cents>=0), sale_cents INTEGER CHECK(sale_cents>=0),
 featured INTEGER NOT NULL CHECK(featured IN (0,1)), new_arrival INTEGER NOT NULL CHECK(new_arrival IN (0,1)),
 seo_title TEXT NOT NULL, seo_description TEXT NOT NULL, source TEXT NOT NULL,
 UNIQUE(code,stage)
);
CREATE TABLE IF NOT EXISTS cms_variants (
 id INTEGER PRIMARY KEY, revision_id INTEGER NOT NULL REFERENCES cms_product_revisions(id) ON DELETE CASCADE,
 sku TEXT NOT NULL, size TEXT NOT NULL, color TEXT NOT NULL, stock INTEGER NOT NULL CHECK(stock>=0),
 UNIQUE(revision_id,sku), UNIQUE(revision_id,size,color)
);
CREATE TABLE IF NOT EXISTS cms_library (
 id TEXT PRIMARY KEY, title TEXT NOT NULL, alt TEXT NOT NULL, folder TEXT NOT NULL,
 original TEXT, content BLOB, mime TEXT NOT NULL, width INTEGER NOT NULL, height INTEGER NOT NULL,
 CHECK ((original IS NULL) != (content IS NULL))
);
CREATE TABLE IF NOT EXISTS cms_gallery (
 revision_id INTEGER NOT NULL REFERENCES cms_product_revisions(id) ON DELETE CASCADE,
 media_id TEXT NOT NULL REFERENCES cms_library(id), position INTEGER NOT NULL,
 PRIMARY KEY(revision_id,media_id), UNIQUE(revision_id,position)
);
CREATE TABLE IF NOT EXISTS cms_media_variants (
 media_id TEXT NOT NULL REFERENCES cms_library(id) ON DELETE CASCADE,
 width INTEGER NOT NULL, format TEXT NOT NULL CHECK(format IN ('avif','webp')),
 content BLOB NOT NULL, PRIMARY KEY(media_id,width,format)
);
CREATE TABLE IF NOT EXISTS cms_collections (
 id INTEGER PRIMARY KEY, slug TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
 description TEXT NOT NULL, visible INTEGER NOT NULL CHECK(visible IN (0,1))
);
CREATE TABLE IF NOT EXISTS cms_assignments (
 revision_id INTEGER NOT NULL REFERENCES cms_product_revisions(id) ON DELETE CASCADE,
 collection_id INTEGER NOT NULL REFERENCES cms_collections(id), PRIMARY KEY(revision_id,collection_id)
);
CREATE TABLE IF NOT EXISTS cms_settings (
 stage TEXT PRIMARY KEY CHECK(stage IN ('draft','live')), content TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cms_sections (
 stage TEXT NOT NULL REFERENCES cms_settings(stage), key TEXT NOT NULL, position INTEGER NOT NULL,
 visible INTEGER NOT NULL CHECK(visible IN (0,1)), content TEXT NOT NULL,
 PRIMARY KEY(stage,key), UNIQUE(stage,position)
);
CREATE TABLE IF NOT EXISTS cms_navigation (
 stage TEXT NOT NULL REFERENCES cms_settings(stage), position INTEGER NOT NULL, label TEXT NOT NULL,
 destination TEXT NOT NULL, PRIMARY KEY(stage,position)
);
CREATE TABLE IF NOT EXISTS cms_enquiries (
 id TEXT PRIMARY KEY, code TEXT NOT NULL REFERENCES cms_products(code), product_name TEXT NOT NULL,
 sku TEXT NOT NULL, size TEXT NOT NULL, color TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity BETWEEN 1 AND 5),
 message TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'New' CHECK(status IN ('New','Contacted','Converted','Closed')),
 created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS cms_enquiries_status_created ON cms_enquiries(status,created);
CREATE TABLE IF NOT EXISTS cms_enquiry_notes (
 enquiry_id TEXT PRIMARY KEY REFERENCES cms_enquiries(id) ON DELETE CASCADE,
 notes TEXT NOT NULL, updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS cms_product_details (
 revision_id INTEGER PRIMARY KEY REFERENCES cms_product_revisions(id) ON DELETE CASCADE,
 dispatch_min INTEGER, dispatch_max INTEGER, measurements TEXT NOT NULL,
 CHECK (dispatch_min IS NULL OR dispatch_min >= 0),
 CHECK (dispatch_max IS NULL OR dispatch_max >= dispatch_min)
);
CREATE TABLE IF NOT EXISTS cms_unknown_stock (
 revision_id INTEGER NOT NULL, sku TEXT NOT NULL,
 PRIMARY KEY (revision_id,sku),
 FOREIGN KEY (revision_id,sku) REFERENCES cms_variants(revision_id,sku) ON DELETE CASCADE ON UPDATE CASCADE
);
CREATE TABLE IF NOT EXISTS cms_restock_interest (
 code TEXT NOT NULL REFERENCES cms_products(code) ON DELETE CASCADE,
 email TEXT NOT NULL, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (code,email)
);
CREATE TABLE IF NOT EXISTS cms_audit (
 id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), action TEXT NOT NULL,
 subject TEXT NOT NULL, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

PRODUCT_FIELDS = (
    'name', 'description', 'fabric', 'care', 'specifications', 'color', 'category', 'availability',
    'price_cents', 'sale_cents', 'featured', 'new_arrival', 'seo_title', 'seo_description', 'source',
)

DEFAULTS = {
    'brand': 'AYAVI', 'instagram': 'ayavi.in', 'instagram_destination': '', 'logo': '', 'favicon': '',
    'email': '', 'phone': '', 'address': '', 'social_label': '', 'social_url': '', 'currency': 'INR',
    'shipping': 'AYAVI lists dispatch within 12–15 days for made-to-order pieces. Confirm the estimate with the studio.',
    'returns': 'Confirm the applicable exchange and return terms with the studio before ordering.',
    'privacy': '', 'terms': '', 'announcement': '', 'seo_title': 'AYAVI',
    'seo_description': 'Explore AYAVI’s original Kota, Tussar and Chanderi sets.',
    'store_open': True, 'restock_enquiries': True, 'footer': '', 'about': 'AYAVI makes clothing for everyday celebrations.',
    'planned_mode': 'Instagram', 'provider': 'None', 'gateway_enabled': False, 'gateway_environment': 'Test',
    'checkout_cta': 'Continue to checkout', 'featured_collection': '', 'featured_products': [],
    'size_guide': '', 'studio_notes': '', 'textile_notes': '', 'service_faq': '', 'care_guide': '',
}
SECTIONS = {
    'hero': {'heading': 'Soft by nature.', 'subtitle': 'Kota, Tussar and Chanderi sets for the days you want to dress up a little.',
             'cta': 'Explore the collection', 'url': '/shop', 'media': ''},
    'lookbook': {'heading': 'The collection', 'subtitle': '', 'cta': 'Browse the collection', 'url': '/shop', 'media': ''},
    'fabrics': {'heading': 'From fabric to form', 'subtitle': '', 'cta': '', 'url': '', 'media': ''},
    'story': {'heading': 'Made for you.', 'subtitle': 'AYAVI began with three years of planning and a simple aim: clothing that feels good on an ordinary day and special enough to dress up in.',
              'cta': 'Ask about a custom piece', 'url': '/support', 'media': ''},
    'enquiry': {'heading': 'Ask the studio', 'subtitle': 'Choose a design and tell us what you’re looking for. The studio can confirm availability and ordering details.',
                'cta': 'Find a piece', 'url': '/shop', 'media': ''},
    'banner': {'heading': 'From the studio', 'subtitle': '', 'cta': '', 'url': '', 'media': ''},
}
NAVIGATION = (('Collection', '/shop'), ('Lookbook', '/#lookbook'), ('The studio', '/#studio'))


def connection():
    return current_app.extensions['ayavi_db']()


def studio_only():
    if not g.user or g.user['role'] != 'admin':
        abort(404)


def audit(action, subject):
    connection().execute('INSERT INTO cms_audit(user_id,action,subject) VALUES (?,?,?)',
                         (g.user['id'], action, subject))


def field(name, size, required=False):
    value = request.form.get(name, '').strip()
    if len(value) > size or (required and not value):
        raise ValueError(f'Check the {name.replace("_", " ")} field.')
    return value


def upload_reference(row):
    path = row['original'] or url_for('cms.media_file', media_id=row['id'])
    return [path, row['width'], row['height'], row['alt']]


def responsive_media(sources):
    prefix = request.script_root + '/catalog-media/'
    identifiers = sorted({path[len(prefix):] for path in sources if path.startswith(prefix)})
    output = {}
    for offset in range(0, len(identifiers), 250):
        batch = identifiers[offset:offset + 250]
        placeholders = ','.join('?' for _ in batch)
        for row in connection().execute(f'SELECT media_id,width,format FROM cms_media_variants WHERE media_id IN ({placeholders}) ORDER BY width', batch):
            source = url_for('cms.media_file', media_id=row['media_id'])
            variant = url_for('cms.media_file', media_id=row['media_id'], view=f"{row['width']}.{row['format']}")
            output.setdefault(source, {'avif': [], 'webp': []})[row['format']].append((variant, row['width']))
    return output


def copy_revision(db, source, stage):
    destination = db.execute('SELECT id FROM cms_product_revisions WHERE code=? AND stage=?',
                             (source['code'], stage)).fetchone()
    if destination:
        db.execute('DELETE FROM cms_product_revisions WHERE id=?', (destination['id'],))
    names = ','.join(PRODUCT_FIELDS)
    marks = ','.join('?' for _ in PRODUCT_FIELDS)
    revision = db.execute(f'INSERT INTO cms_product_revisions(code,stage,{names}) VALUES (?,?,{marks}) RETURNING id',
                          (source['code'], stage, *(source[key] for key in PRODUCT_FIELDS))).fetchone()['id']
    db.execute("""INSERT INTO cms_variants(revision_id,sku,size,color,stock)
                  SELECT ?,sku,size,color,stock FROM cms_variants WHERE revision_id=?""", (revision, source['id']))
    db.execute("""INSERT INTO cms_unknown_stock(revision_id,sku)
                  SELECT ?,sku FROM cms_unknown_stock WHERE revision_id=?""", (revision, source['id']))
    db.execute("""INSERT INTO cms_product_details(revision_id,dispatch_min,dispatch_max,measurements)
                  SELECT ?,dispatch_min,dispatch_max,measurements FROM cms_product_details WHERE revision_id=?""", (revision, source['id']))
    db.execute("""INSERT INTO cms_gallery(revision_id,media_id,position)
                  SELECT ?,media_id,position FROM cms_gallery WHERE revision_id=?""", (revision, source['id']))
    db.execute("""INSERT INTO cms_assignments(revision_id,collection_id)
                  SELECT ?,collection_id FROM cms_assignments WHERE revision_id=?""", (revision, source['id']))


def seed_catalog(app, db, originals, posts, sizes):
    db.executescript(SCHEMA)
    if db.execute("SELECT 1 FROM cms_settings WHERE stage='live'").fetchone():
        append_original_products(app, db, originals, posts, sizes)
        return
    base_posts = {post['path']: post for post in posts}
    with db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute("SELECT 1 FROM cms_settings WHERE stage='live'").fetchone():
            return
        for stage in ('draft', 'live'):
            db.execute('INSERT INTO cms_settings VALUES (?,?)', (stage, json.dumps(DEFAULTS)))
            db.executemany('INSERT INTO cms_sections VALUES (?,?,?,?,?)', [
                (stage, key, i, int(key != 'banner'), json.dumps(content))
                for i, (key, content) in enumerate(SECTIONS.items())
            ])
            db.executemany('INSERT INTO cms_navigation VALUES (?,?,?,?)', [
                (stage, i, label, path) for i, (label, path) in enumerate(NAVIGATION)
            ])
        for original in originals.values():
            insert_original_product(app, db, original, base_posts, sizes)


def append_original_products(app, db, originals, posts, sizes):
    additions = [original for original in originals.values() if original.get('availability')]
    base_posts = {post['path']: post for post in posts}
    with db:
        for original in additions:
            insert_original_product(app, db, original, base_posts, sizes)


def insert_original_product(app, db, original, base_posts, sizes):
    code = original['code']
    added = db.execute('INSERT INTO cms_products(code,slug,created) VALUES (?,?,?) '
                       'ON CONFLICT DO NOTHING RETURNING code',
                       (code, original['slug'], original['post_date'] + ' 00:00:00')).fetchone()
    if not added:
        return
    sizes = original.get('sizes', sizes)
    availability = original.get('availability', 'Sold out')
    category = original['category']
    category_slug = category.lower().replace(' ', '-')
    db.execute('INSERT INTO cms_collections(slug,name,description,visible) VALUES (?,?,?,1) ON CONFLICT DO NOTHING',
               (category_slug, category, ''))
    collection = db.execute('SELECT id FROM cms_collections WHERE slug=?', (category_slug,)).fetchone()['id']
    revision_id = db.execute("""
        INSERT INTO cms_product_revisions
        (code,stage,name,description,fabric,care,specifications,color,category,availability,
         featured,new_arrival,seo_title,seo_description,source)
        VALUES (?,'draft',?,?,?,'','',?,?,?,?,1,'','',?) RETURNING id
    """, (code, original['name'], original['description'], original['fabric'], original['color'], category, availability, int('availability' not in original),
          f'https://www.instagram.com/p/{code}/')).fetchone()['id']
    db.executemany('INSERT INTO cms_variants(revision_id,sku,size,color,stock) VALUES (?,?,?,?,0)',
                   [(revision_id, f"{original['slug'].upper()}-{size}", size, original['color']) for size in sizes])
    if 'availability' in original:
        db.executemany('INSERT INTO cms_unknown_stock VALUES (?,?)',
                       [(revision_id, f"{original['slug'].upper()}-{size}") for size in sizes])
    db.execute('INSERT INTO cms_assignments VALUES (?,?)', (revision_id, collection))
    photos = [*base_posts[f'p/{code}']['images'], base_posts[f"reel/{original['reel']}"]['images'][0]]
    for index, (path, width, height, *_) in enumerate(photos):
        media_id = f'original-{code}-{index + 1}'
        db.execute('INSERT INTO cms_library VALUES (?,?,?,?,?,NULL,?,?,?)',
                   (media_id, f"{original['name']} {index + 1}", original['description'],
                    'Original collection', '/' + path.lstrip('/'), 'image/webp', width, height))
        db.execute('INSERT INTO cms_gallery VALUES (?,?,?)', (revision_id, media_id, index))
    if original.get('video'):
        media_id = f'original-{code}-reel'
        db.execute('INSERT INTO cms_library VALUES (?,?,?,?,?,NULL,?,?,?)',
                   (media_id, f"{original['name']} reel", '', 'Original collection',
                    original['video'], 'video/mp4', 0, 0))
        db.execute('INSERT INTO cms_gallery VALUES (?,?,?)', (revision_id, media_id, len(photos)))
    photo_order = 'id' if app.extensions['ayavi_postgres'] else 'rowid'
    for photo in db.execute(f'SELECT * FROM photos WHERE design=? ORDER BY {photo_order}', (code,)).fetchall():
        media_id = 'legacy-' + photo['id']
        db.execute('INSERT INTO cms_library VALUES (?,?,?,?,NULL,?,?,?,?)',
                   (media_id, photo['alt'], photo['alt'], 'Studio uploads', photo['data'],
                    'image/webp', photo['width'], photo['height']))
        position = db.execute('SELECT count(*) FROM cms_gallery WHERE revision_id=?', (revision_id,)).fetchone()[0]
        db.execute('INSERT INTO cms_gallery VALUES (?,?,?)', (revision_id, media_id, position))
    draft = db.execute('SELECT * FROM cms_product_revisions WHERE id=?', (revision_id,)).fetchone()
    copy_revision(db, draft, 'live')


def gallery_for(revision_id):
    return connection().execute("""
        SELECT media.id,media.title,media.alt,media.folder,media.original,media.mime,media.width,media.height
        FROM cms_gallery gallery JOIN cms_library media ON media.id=gallery.media_id
        WHERE gallery.revision_id=? ORDER BY gallery.position
    """, (revision_id,)).fetchall()


def variant_rows(revision_id):
    return connection().execute("""
        SELECT v.id,v.revision_id,v.sku,v.size,v.color,CASE WHEN u.sku IS NULL THEN v.stock ELSE NULL END AS stock
        FROM cms_variants v LEFT JOIN cms_unknown_stock u ON u.revision_id=v.revision_id AND u.sku=v.sku
        WHERE v.revision_id=? ORDER BY v.id
    """, (revision_id,)).fetchall()


def products(stage='live'):
    cache = g.setdefault('cms_products', {})
    if stage in cache:
        return cache[stage]
    db = connection()
    sort = 'products.created DESC, products.code' if current_app.extensions['ayavi_postgres'] else 'products.rowid'
    rows = db.execute(f"""
        SELECT revisions.*, products.slug, products.created AS post_date, details.dispatch_min,
               details.dispatch_max, details.measurements
        FROM cms_products products JOIN cms_product_revisions revisions ON revisions.code=products.code
        LEFT JOIN cms_product_details details ON details.revision_id=revisions.id
        WHERE revisions.stage=? AND products.archived=0 ORDER BY {sort}
    """, (stage,)).fetchall()
    output = {}
    for row in rows:
        images = [upload_reference(media) for media in gallery_for(row['id']) if media['mime'].startswith('image/')]
        videos = [upload_reference(media)[0] for media in gallery_for(row['id']) if media['mime'].startswith('video/')]
        collections = db.execute("""
            SELECT c.* FROM cms_assignments a JOIN cms_collections c ON c.id=a.collection_id
            WHERE a.revision_id=? AND (?='draft' OR c.visible=1) ORDER BY c.name
        """, (row['id'], stage)).fetchall()
        variants = [dict(variant) for variant in variant_rows(row['id'])]
        img = images[0][0] if images else ''
        output[row['code']] = {
            **dict(row), 'images': images, 'videos': videos, 'variants': variants, 'collections': collections,
            'image': img, 'original_primary': img == f"/assets/instagram/{row['code']}-01.webp",
        }
    cache[stage] = output
    return output


def site_content(stage='live'):
    cache = g.setdefault('cms_site_content', {})
    if stage in cache:
        return cache[stage]
    db = connection()
    values = json.loads(db.execute('SELECT content FROM cms_settings WHERE stage=?', (stage,)).fetchone()['content'])
    values = {**DEFAULTS, **values}
    if values['seo_title'] == 'AYAVI | Made-to-order clothing':
        values['seo_title'] = values['brand']
    values['instagram_profile'] = f"https://www.instagram.com/{values['instagram']}/"
    values['instagram_link'] = values['instagram_destination'] or f"https://ig.me/m/{values['instagram']}"
    values['active_mode'] = 'Instagram'
    for key in ('logo', 'favicon'):
        media = db.execute('SELECT id, original, width, height, alt FROM cms_library WHERE id=?', (values[key],)).fetchone()
        values[key + '_url'] = upload_reference(media)[0] if media else '/assets/ayavi-logo.webp'
    values['sections'] = []
    for row in db.execute('SELECT * FROM cms_sections WHERE stage=? ORDER BY position', (stage,)):
        content = {**dict(row), **json.loads(row['content'])}
        media = db.execute('SELECT id, original, width, height, alt FROM cms_library WHERE id=?', (content.get('media', ''),)).fetchone()
        content['image'] = upload_reference(media) if media else None
        if content['key'] == 'hero':
            content['campaign_media'] = content.get('campaign_media', [])
            content['campaign_framing'] = content.get('campaign_framing', {})
            content['campaign_images'] = []
            content['campaign_settings'] = {}
            if media:
                content['campaign_settings'][content['image'][0]] = content['campaign_framing'].get(media['id'], {})
            for media_id in content['campaign_media']:
                image = db.execute('SELECT id, original, width, height, alt FROM cms_library WHERE id=?', (media_id,)).fetchone()
                if image:
                    reference = upload_reference(image)
                    content['campaign_images'].append(reference)
                    content['campaign_settings'][reference[0]] = content['campaign_framing'].get(media_id, {})
        values['sections'].append(content)
    # Older databases acquire the new sections without overwriting owner-authored rows.
    for key, before in (('fabrics', 'story'), ('enquiry', 'banner')):
        if all(section['key'] != key for section in values['sections']):
            index = next((i for i, section in enumerate(values['sections']) if section['key'] == before), len(values['sections']))
            values['sections'].insert(index, {**SECTIONS[key], 'key': key, 'visible': True, 'image': None})
    values['navigation'] = db.execute('SELECT label,destination FROM cms_navigation WHERE stage=? ORDER BY position',
                                      (stage,)).fetchall()
    cache[stage] = values
    return values


def money(cents, currency):
    return '' if cents is None else f'{currency} {Decimal(cents) / 100:,.2f}'


def price_input(cents):
    return '' if cents is None else f'{Decimal(cents) / 100:.2f}'


def csv_cell(value):
    if isinstance(value, str) and (value.startswith(('\t', '\r', '\n'))
                                   or value.lstrip().startswith(('=', '+', '-', '@', '＝', '＋', '－', '＠'))):
        return "'" + value
    return value

def parsed_price(name):
    text = field(name, 14)
    if not text:
        return None
    if not re.fullmatch(r'[0-9]{1,7}(?:\.[0-9]{1,2})?', text):
        raise ValueError('Use a price between 0 and 9,999,999.99.')
    try:
        return int(Decimal(text) * 100)
    except InvalidOperation as error:
        raise ValueError('Invalid price.') from error


def valid_slug(name):
    slug = field(name, 64, True)
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug):
        raise ValueError('Use a URL slug made of lowercase letters, numbers and single hyphens.')
    return slug


def get_draft(code):
    row = connection().execute("""
        SELECT r.*,p.slug,p.archived,d.dispatch_min,d.dispatch_max,d.measurements,
          (SELECT max(a.created) FROM cms_audit a WHERE a.action='publish' AND a.subject=r.code) AS published_at,
          EXISTS(SELECT 1 FROM cms_product_revisions live WHERE live.code=p.code AND live.stage='live') AS published
        FROM cms_product_revisions r JOIN cms_products p ON p.code=r.code
        LEFT JOIN cms_product_details d ON d.revision_id=r.id
        WHERE r.code=? AND r.stage='draft'
    """, (code,)).fetchone()
    if not row:
        abort(404)
    return row


def product_form():
    values: dict[str, str | int | None] = {name: field(name, limit, name in ('name', 'availability')) for name, limit in {
        'name': 100, 'description': 1600, 'fabric': 160, 'care': 1000, 'specifications': 1400,
        'color': 80, 'category': 80, 'availability': 24, 'seo_title': 100, 'seo_description': 200,
    }.items()}
    if values['availability'] not in PRODUCT_STATES:
        raise ValueError('Choose a valid availability.')
    price, sale = parsed_price('price'), parsed_price('sale_price')
    if sale is not None and (price is None or sale >= price):
        raise ValueError('A sale price must be below the regular price.')
    values.update(price_cents=price, sale_cents=sale,
                  featured=int('featured' in request.form), new_arrival=int('new_arrival' in request.form))
    days = [field(key, 3) for key in ('dispatch_min', 'dispatch_max')]
    if any(day and not re.fullmatch(r'[0-9]{1,3}', day) for day in days):
        raise ValueError('Use a whole number of days for dispatch.')
    dispatch_min, dispatch_max = [int(day) if day else None for day in days]
    if dispatch_max is not None and (dispatch_min is None or dispatch_max < dispatch_min):
        raise ValueError('Set a valid dispatch range, or enter the minimum only.')
    values.update(dispatch_min=dispatch_min, dispatch_max=dispatch_max, measurements=field('measurements', 2000))
    columns = [request.form.getlist(f'variant_{key}') for key in ('sku', 'size', 'color', 'stock')]
    if len({len(column) for column in columns}) != 1 or len(columns[0]) > 80:
        raise ValueError('Use up to 80 complete variant rows.')
    variants = []
    for sku, size, color, stock in zip(*columns):
        sku, size, color, stock = (value.strip() for value in (sku, size, color, stock))
        if not any((sku, size, color)):
            continue
        if not all((sku, size, color)) or max(len(sku), len(size), len(color)) > 80 or (stock and not re.fullmatch(r'[0-9]{1,6}', stock)):
            raise ValueError('Enter each variant’s SKU, size and colour. Leave stock blank when unknown.')
        variants.append((sku, size, color, int(stock) if stock else None))
    if len({row[0].casefold() for row in variants}) != len(variants) or len({(row[1].casefold(), row[2].casefold()) for row in variants}) != len(variants):
        raise ValueError('Each variant needs a unique SKU and size/colour combination.')
    ids = request.form.getlist('gallery')
    if len(ids) > 40 or len(ids) != len(set(ids)):
        raise ValueError('Select up to 40 distinct media files.')
    collection_ids = request.form.getlist('collections')
    return values, variants, ids, collection_ids


def save_product(code, existing):
    values, variants, media_ids, collections = product_form()
    if any(not item.isascii() or not item.isdecimal() or len(item) > 9 for item in collections):
        raise ValueError('A selected collection is invalid.')
    collections = [int(item) for item in collections]
    db = connection()
    with db:
        db.execute('BEGIN IMMEDIATE')
        if existing and get_draft(code)['archived']:
            raise ValueError('Restore this product before editing it.')
        if not existing:
            db.execute('INSERT INTO cms_products(code,slug) VALUES (?,?)', (code, valid_slug('slug')))
        values['source'] = existing['source'] if existing else ''
        names = ','.join(PRODUCT_FIELDS)
        placeholders = ','.join('?' for _ in PRODUCT_FIELDS)
        updates = ','.join(f'{name}=excluded.{name}' for name in PRODUCT_FIELDS)
        revision = db.execute(f"""
            INSERT INTO cms_product_revisions(code,stage,{names}) VALUES (?,'draft',{placeholders})
            ON CONFLICT(code,stage) DO UPDATE SET {updates} RETURNING id
        """, (code, *(values[name] for name in PRODUCT_FIELDS))).fetchone()['id']
        for table in ('cms_variants', 'cms_gallery', 'cms_assignments'):
            db.execute(f'DELETE FROM {table} WHERE revision_id=?', (revision,))
        for item in media_ids:
            if not db.execute('SELECT 1 FROM cms_library WHERE id=?', (item,)).fetchone():
                raise ValueError('A selected media file is no longer available.')
        if len(collections) != len(set(collections)) or any(not db.execute(
                'SELECT 1 FROM cms_collections WHERE id=?', (item,)).fetchone() for item in collections):
            raise ValueError('A selected collection is invalid.')
        db.executemany('INSERT INTO cms_gallery VALUES (?,?,?)',
                       [(revision, item, position) for position, item in enumerate(media_ids)])
        db.executemany('INSERT INTO cms_assignments VALUES (?,?)', [(revision, item) for item in collections])
        db.executemany('INSERT INTO cms_variants(revision_id,sku,size,color,stock) VALUES (?,?,?,?,?)',
                       [(revision, sku, size, color, stock or 0) for sku, size, color, stock in variants])
        db.executemany('INSERT INTO cms_unknown_stock VALUES (?,?)',
                       [(revision, sku) for sku, _, _, stock in variants if stock is None])
        db.execute("""INSERT INTO cms_product_details VALUES (?,?,?,?) ON CONFLICT(revision_id) DO UPDATE SET
                   dispatch_min=excluded.dispatch_min, dispatch_max=excluded.dispatch_max, measurements=excluded.measurements""",
                   (revision, values['dispatch_min'], values['dispatch_max'], values['measurements']))
        audit('Saved product draft', code)


def cms_page(title, view, **values):
    return render_template('admin-cms.html', title=title, view=view, **values)


@studio.get('/admin/sign-in')
def sign_in_entry():
    return redirect('/studio-admin/sign-in')


@studio.get('/admin')
def dashboard():
    if not g.user:
        return redirect(url_for('cms.sign_in_entry'))
    studio_only()
    db = connection()
    metrics = {
        'New website orders': db.execute("SELECT count(*) FROM orders WHERE status='Submitted'").fetchone()[0]
                              + db.execute("SELECT count(*) FROM shopping_requests WHERE status='Submitted'").fetchone()[0],
        'Published products': len(products()),
        'Product drafts': db.execute("""
            SELECT count(*) FROM cms_product_revisions r JOIN cms_products p ON r.code=p.code
            WHERE r.stage='draft' AND p.archived=0
        """).fetchone()[0],
        'New enquiries': db.execute("SELECT count(*) FROM cms_enquiries WHERE status='New'").fetchone()[0],
        'Library files': db.execute('SELECT count(*) FROM cms_library').fetchone()[0],
    }
    history = db.execute('SELECT * FROM cms_audit ORDER BY id DESC LIMIT 25').fetchall()
    return cms_page('Studio overview', 'overview', metrics=metrics, history=history)


@studio.get('/admin/products')
@studio.get('/admin/inventory')
def product_list():
    studio_only()
    rows = connection().execute("""
        SELECT r.name,p.code,p.slug,p.archived,r.availability,r.price_cents,
               COALESCE((SELECT sum(stock) FROM cms_variants WHERE revision_id=r.id),0) AS stock,
               EXISTS(SELECT 1 FROM cms_product_revisions live WHERE live.code=p.code AND live.stage='live') AS published
        FROM cms_products p JOIN cms_product_revisions r ON r.code=p.code AND r.stage='draft'
        ORDER BY p.archived,p.created DESC
    """).fetchall()
    return cms_page('Inventory' if request.path.endswith('/inventory') else 'Products', 'products', rows=rows)


@studio.get('/admin/products.csv')
def export_products():
    studio_only()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(('Product ID', 'Name', 'URL slug', 'SKU', 'Size', 'Colour', 'Draft stock', 'Regular price', 'Sale price'))
    rows = connection().execute("""
        SELECT p.code,r.name,p.slug,v.sku,v.size,v.color,CASE WHEN u.sku IS NULL THEN v.stock ELSE NULL END AS stock,r.price_cents,r.sale_cents
        FROM cms_product_revisions r JOIN cms_products p ON p.code=r.code
        LEFT JOIN cms_variants v ON v.revision_id=r.id
        LEFT JOIN cms_unknown_stock u ON u.revision_id=v.revision_id AND u.sku=v.sku
        WHERE r.stage='draft' AND p.archived=0
        ORDER BY r.name,v.id
    """).fetchall()
    for row in rows:
        values = [row[key] for key in row.keys()]
        values[-2:] = [f'{Decimal(value)/100:.2f}' if value is not None else '' for value in values[-2:]]
        writer.writerow(map(csv_cell, values))
    return current_app.response_class(output.getvalue(), mimetype='text/csv',
                                      headers={'Content-Disposition': 'attachment; filename=ayavi-inventory.csv'})


@studio.route('/admin/products/new', methods=['GET', 'POST'])
@studio.route('/admin/products/<code>', methods=['GET', 'POST'])
def product_editor(code=None):
    studio_only()
    existing = get_draft(code) if code else None
    if request.method == 'POST':
        code = code or ('product-' + secrets.token_hex(8))
        try:
            save_product(code, existing)
        except (ValueError, current_app.extensions['ayavi_integrity_error']) as error:
            flash(str(error) if isinstance(error, ValueError) else 'This URL slug, media or variant is already in use.', 'error')
            return editor_view(existing, request.form), 400
        flash('Product draft saved.')
        return redirect(url_for('cms.product_editor', code=code), code=303)
    return editor_view(existing)


def editor_view(existing, submitted=None):
    db = connection()
    revision = existing['id'] if existing else None
    media = db.execute('SELECT id,title,alt,folder,mime FROM cms_library ORDER BY folder,title').fetchall()
    gallery = gallery_for(revision) if revision else []
    collections = db.execute('SELECT * FROM cms_collections ORDER BY name').fetchall()
    assignments = {str(row[0]) for row in db.execute('SELECT collection_id FROM cms_assignments WHERE revision_id=?', (revision,))}
    variants = variant_rows(revision) if revision else []
    if submitted is not None:
        columns = [submitted.getlist(f'variant_{key}') for key in ('sku', 'size', 'color', 'stock')]
        variants = [dict(zip(('sku', 'size', 'color', 'stock'), values))
                    for values in list(zip(*columns))[:80]]
        gallery = [row for media_id in submitted.getlist('gallery')[:40]
                   if (row := db.execute('SELECT id,title,mime FROM cms_library WHERE id=?', (media_id,)).fetchone())]
        assignments = set(submitted.getlist('collections'))
    return cms_page('Edit product' if existing else 'New product', 'product', product=existing, media=media,
                    gallery=gallery, variants=variants, collections=collections,
                    assignments=assignments, availability=PRODUCT_STATES, submitted=submitted)



@studio.post('/admin/products/<code>/action')
def product_action(code):
    studio_only()
    action = request.form.get('action')
    db = connection()
    with db:
        db.execute('BEGIN IMMEDIATE')
        draft = get_draft(code)
        if action == 'publish' and not draft['archived']:
            if not any(row['mime'].startswith('image/') for row in gallery_for(draft['id'])):
                flash('Add at least one product image before publishing.', 'error')
                return redirect(url_for('cms.product_editor', code=code), code=303)
            variants = variant_rows(draft['id'])
            if not variants or (draft['availability'] == 'Available' and not any(row['stock'] for row in variants)):
                flash('Add a variant and record stock before marking the product Available.', 'error')
                return redirect(url_for('cms.product_editor', code=code), code=303)
            duplicate = db.execute('''
                SELECT 1 FROM cms_variants draft JOIN cms_variants live ON lower(draft.sku)=lower(live.sku)
                JOIN cms_product_revisions revision ON live.revision_id=revision.id
                WHERE draft.revision_id=? AND revision.stage='live' AND revision.code!=?
            ''', (draft['id'], code)).fetchone()
            if duplicate:
                flash('Use SKUs that do not appear on another published product.', 'error')
                return redirect(url_for('cms.product_editor', code=code), code=303)
            copy_revision(db, draft, 'live')
        elif action == 'unpublish':
            db.execute("DELETE FROM cms_product_revisions WHERE code=? AND stage='live'", (code,))
        elif action == 'archive' and request.form.get('confirm') == 'yes':
            db.execute('UPDATE cms_products SET archived=1 WHERE code=?', (code,))
            db.execute("DELETE FROM cms_product_revisions WHERE code=? AND stage='live'", (code,))
        elif action == 'restore' and draft['archived']:
            db.execute('UPDATE cms_products SET archived=0 WHERE code=?', (code,))
        elif action == 'duplicate' and not draft['archived']:
            source = draft['code']
            code = 'product-' + secrets.token_hex(8)
            suffix = secrets.token_hex(3)
            db.execute('INSERT INTO cms_products(code,slug) VALUES (?,?)', (code, f"{draft['slug'][:50]}-copy-{suffix}"))
            original = dict(draft)
            source_id = original['id']
            copy_revision(db, {**original, 'code': code, 'name': original['name'][:90] + ' copy', 'id': source_id}, 'draft')
            db.execute("UPDATE cms_variants SET sku=substr(sku,1,72)||'-'||? WHERE revision_id=(SELECT id FROM cms_product_revisions WHERE code=? AND stage='draft')",
                       (suffix, code))
            audit(action, source + ' → ' + code)
            flash('Created a private copy.')
            return redirect(url_for('cms.product_editor', code=code), code=303)
        else:
            abort(400)
        audit(action, code)
    flash('Product updated.')
    return redirect(url_for('cms.product_editor', code=code), code=303)


@studio.route('/admin/collections', methods=['GET', 'POST'])
def collection_editor():
    studio_only()
    db = connection()
    if request.method == 'POST':
        try:
            slug, name, description = valid_slug('slug'), field('name', 100, True), field('description', 900)
            collection_id = field('id', 14)
            if collection_id and (not collection_id.isascii() or not collection_id.isdecimal() or len(collection_id) > 9):
                raise ValueError('Invalid collection.')
            visible = int('visible' in request.form)
            with db:
                if collection_id:
                    changed = db.execute('UPDATE cms_collections SET name=?,slug=?,description=?,visible=? WHERE id=?',
                                         (name, slug, description, visible, int(collection_id))).rowcount
                    if not changed:
                        abort(404)
                else:
                    db.execute('INSERT INTO cms_collections(slug,name,description,visible) VALUES (?,?,?,?)',
                               (slug, name, description, visible))
                audit('Saved collection', slug)
        except (ValueError, current_app.extensions['ayavi_integrity_error']) as error:
            flash(str(error) if isinstance(error, ValueError) else 'That collection slug is already in use.', 'error')
        else:
            flash('Collection saved.')
        return redirect(url_for('cms.collection_editor'), code=303)
    return cms_page('Collections and categories', 'collections',
                    collections=db.execute('SELECT * FROM cms_collections ORDER BY name').fetchall())


def decode_upload(upload: FileStorage) -> tuple[bytes, str, int, int]:
    data = upload.read()
    limit_mb = current_app.config['MAX_UPLOAD_FILE_MB']
    if not data or len(data) > limit_mb * 1024 * 1024:
        raise ValueError(f'Use files smaller than {limit_mb} MB.')
    # Keep upload responses non-executable. Browsers decode the validated MP4 container as video.
    if len(data) >= 28 and data[4:8] == b'ftyp' and upload.mimetype == 'video/mp4':
        size = int.from_bytes(data[:4], 'big')
        if not 16 <= size <= len(data) - 8 or b'mdat' not in data[size:] or b'moov' not in data[size:]:
            raise ValueError('Upload a complete MP4 video.')
        return data, 'video/mp4', 0, 0
    try:
        with Image.open(io.BytesIO(data), formats=('JPEG', 'PNG', 'WEBP', 'AVIF')) as image:
            if image.width * image.height > MAX_PHOTO_PIXELS:
                raise ValueError('Use images below 24 megapixels.')
            optimized = ImageOps.exif_transpose(image).convert('RGBA' if 'A' in image.getbands() else 'RGB')
            optimized.thumbnail((4096, 4096))
            output = io.BytesIO()
            optimized.save(output, 'WEBP', quality=86)
            return output.getvalue(), 'image/webp', optimized.width, optimized.height
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError('Choose a valid JPG, PNG, WebP, AVIF or MP4 file.') from error


def content_media(content):
    return (*[content.get(key) for key in ('logo', 'favicon', 'media')], *content.get('campaign_media', []))


def media_referenced(db, media_id):
    if db.execute('SELECT 1 FROM cms_gallery WHERE media_id=?', (media_id,)).fetchone():
        return True
    for row in db.execute('SELECT content FROM cms_settings UNION ALL SELECT content FROM cms_sections'):
        if media_id in content_media(json.loads(row['content'])):
            return True
    return False


def image_variants(data, mime):
    if mime != 'image/webp':
        return []
    variants = []
    with Image.open(io.BytesIO(data), formats=('WEBP',)) as image:
        for width in sorted({min(width, image.width) for width in (480, 640, 800, 1200)}):
            scaled = image.resize((width, max(1, round(image.height * width / image.width))), Image.Resampling.LANCZOS)
            for kind, quality in (('avif', 50), ('webp', 76)):
                buffer = io.BytesIO()
                scaled.save(buffer, kind.upper(), quality=quality)
                variants.append((width, kind, buffer.getvalue()))
    return variants


@studio.route('/admin/media', methods=['GET', 'POST'])
def media_library():
    studio_only()
    db = connection()
    if request.method == 'POST':
        current_app.extensions['ayavi_limit']('cms-media', g.user['id'], 40)
        try:
            folder, alt = field('folder', 80) or 'Studio', field('alt', 160)
            replace_id = field('replace', 80)
            new = [file for file in request.files.getlist('files') if file.filename]
            if not 1 <= len(new) <= 10 or (replace_id and len(new) != 1):
                raise ValueError('Choose 1–10 files, or one file for replacement.')
            files = []
            for upload in new:
                data, mime, width, height = decode_upload(upload)
                files.append((upload.filename or 'Upload', data, mime, width, height, image_variants(data, mime)))
            with db:
                if replace_id:
                    existing = db.execute('SELECT mime FROM cms_library WHERE id=?', (replace_id,)).fetchone()
                    if not existing:
                        abort(404)
                    title, data, mime, width, height, variants = files[0]
                    if mime.split('/')[0] != existing['mime'].split('/')[0]:
                        raise ValueError('Replace an image with an image or a video with a video.')
                    db.execute("""UPDATE cms_library SET title=?,alt=?,folder=?,original=NULL,content=?,
                                  mime=?,width=?,height=? WHERE id=?""",
                               (title[:100], alt or title[:100], folder, data, mime, width, height, replace_id))
                    db.execute('DELETE FROM cms_media_variants WHERE media_id=?', (replace_id,))
                    db.executemany('INSERT INTO cms_media_variants VALUES (?,?,?,?)', [(replace_id, *variant) for variant in variants])
                    audit('Replaced media', replace_id)
                else:
                    for title, data, mime, width, height, variants in files:
                        media_id = secrets.token_hex(16)
                        db.execute('INSERT INTO cms_library VALUES (?,?,?,?,NULL,?,?,?,?)',
                                   (media_id, title[:100], alt or title[:100], folder, data, mime, width, height))
                        db.executemany('INSERT INTO cms_media_variants VALUES (?,?,?,?)', [(media_id, *variant) for variant in variants])
                        audit('Uploaded media', media_id)
        except ValueError as error:
            flash(str(error), 'error')
        else:
            flash('Media library updated.')
        return redirect(url_for('cms.media_library'), code=303)
    rows = db.execute('SELECT id,title,alt,folder,mime,width,height,length(content) AS bytes FROM cms_library ORDER BY folder,title').fetchall()
    folder = request.args.get('folder', '')
    search = request.args.get('q', '').strip()[:100]
    matching = [row for row in rows if (not folder or row['folder'] == folder)
                and search.casefold() in ' '.join((row['title'], row['alt'], row['folder'])).casefold()]
    return cms_page('Media library', 'media', rows=matching, media_options=rows, media_search=search,
                    folders=sorted({row['folder'] for row in rows}), folder=folder)


@studio.post('/admin/media/<media_id>/details')
def media_details(media_id):
    studio_only()
    try:
        title, folder, alt = field('title', 100, True), field('folder', 80, True), field('alt', 160)
        db = connection()
        with db:
            if not db.execute('UPDATE cms_library SET title=?,folder=?,alt=? WHERE id=?',
                              (title, folder, alt, media_id)).rowcount:
                abort(404)
            audit('Edited media details', media_id)
    except ValueError as error:
        flash(str(error), 'error')
    else:
        flash('Media details saved.')
    return redirect(url_for('cms.media_library'), code=303)


@studio.post('/admin/media/<media_id>/delete')
def delete_media(media_id):
    studio_only()
    db = connection()
    with db:
        db.execute('BEGIN IMMEDIATE')
        if media_referenced(db, media_id):
            flash('This file is used by a product, storefront draft, or live page.', 'error')
        elif request.form.get('confirm') != 'yes':
            abort(400)
        else:
            if not db.execute('DELETE FROM cms_library WHERE id=?', (media_id,)).rowcount:
                abort(404)
            audit('Removed unused media', media_id)
            flash('Unused media removed.')
    return redirect(url_for('cms.media_library'), code=303)


@studio.get('/catalog-media/<media_id>')
def media_file(media_id):
    db = connection()
    row = db.execute('SELECT * FROM cms_library WHERE id=?', (media_id,)).fetchone()
    if not row:
        abort(404)
    live = db.execute("""
        SELECT 1 FROM cms_gallery gallery JOIN cms_product_revisions r ON r.id=gallery.revision_id
        JOIN cms_products p ON r.code=p.code WHERE gallery.media_id=? AND r.stage='live' AND p.archived=0
    """, (media_id,)).fetchone()
    if not live:
        metadata = db.execute("""SELECT content FROM cms_settings WHERE stage='live'
            UNION ALL SELECT content FROM cms_sections WHERE stage='live' AND visible=1""").fetchall()
        live = any(media_id in content_media(json.loads(item['content'])) for item in metadata)
    if not live and (not g.user or g.user['role'] != 'admin'):
        abort(404)
    rendition = request.args.get('view', '')
    if rendition:
        selection = re.fullmatch(r'([0-9]{1,4})\.(avif|webp)', rendition)
        if not selection:
            abort(404)
        width, kind = selection.groups()
        variant = db.execute('SELECT content FROM cms_media_variants WHERE media_id=? AND width=? AND format=?',
                             (media_id, int(width), kind)).fetchone()
        if not variant:
            abort(404)
        response = current_app.response_class(variant['content'], mimetype='image/' + kind)
        response.set_etag(hashlib.sha256(variant['content']).hexdigest())
        response.headers['Cache-Control'] = 'public, max-age=0, must-revalidate' if live else 'no-store'
        return response.make_conditional(request)
    if row['original']:
        return redirect(row['original'])
    response = current_app.response_class(row['content'], mimetype=row['mime'])
    response.set_etag(hashlib.sha256(row['content']).hexdigest())
    response.headers['Cache-Control'] = 'public, max-age=0, must-revalidate' if live else 'no-store'
    return response.make_conditional(request, accept_ranges=True, complete_length=len(row['content']))

def web_url(value, *, local=False):
    if not value:
        return ''
    if any(character.isspace() or ord(character) < 32 for character in value) or '\\' in value:
        raise ValueError('Enter a valid link.')
    parsed = urlsplit(value)
    if local and value.startswith(('/', '#')) and not value.startswith('//'):
        return value
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('Use a site path or an HTTPS link.')
    return value


def image_id(value):
    if value and not connection().execute("SELECT 1 FROM cms_library WHERE id=? AND mime LIKE 'image/%'", (value,)).fetchone():
        raise ValueError('Choose an existing image from the media library.')
    return value


def parse_settings(scope, values):
    if scope == 'brand':
        for key, length in {
            'brand': 64, 'email': 254, 'phone': 60, 'address': 400, 'shipping': 1800, 'returns': 1800,
            'privacy': 5000, 'terms': 5000, 'announcement': 160, 'footer': 400, 'about': 4000,
            'seo_title': 100, 'seo_description': 200, 'social_label': 45, 'size_guide': 2400,
            'studio_notes': 2400, 'textile_notes': 2400, 'service_faq': 2400, 'care_guide': 2400,
        }.items():
            values[key] = field(key, length, key == 'brand')
        if values['email'] and not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', values['email']):
            raise ValueError('Enter a valid studio email address.')
        values['social_url'] = web_url(field('social_url', 500))
        if values['social_url'] and not values['social_label']:
            raise ValueError('Give the additional social link a label.')
        values['logo'] = image_id(field('logo', 80))
        values['favicon'] = image_id(field('favicon', 80))
        values['store_open'] = 'store_open' in request.form
        if 'restock_policy' in request.form:
            values['restock_enquiries'] = 'restock_enquiries' in request.form
    elif scope == 'instagram':
        handle = field('instagram', 30, True).lstrip('@')
        destination = web_url(field('instagram_destination', 300))
        if not re.fullmatch(r'[A-Za-z0-9_.]{1,30}', handle):
            raise ValueError('Use an Instagram username with letters, numbers, dots or underscores.')
        if destination:
            parsed = urlsplit(destination)
            host = parsed.hostname
            valid = (host == 'ig.me' and parsed.path.rstrip('/').lower() == f'/m/{handle.lower()}') or (
                host in ('instagram.com', 'www.instagram.com') and parsed.path.rstrip('/').lower() == f'/{handle.lower()}')
            if not valid or parsed.query or parsed.fragment or parsed.port:
                raise ValueError('Enter the profile or ig.me direct-message URL for this Instagram username.')
        values.update(instagram=handle, instagram_destination=destination)
    elif scope == 'payment':
        currency, mode, provider, environment = (field(key, 40, True) for key in (
            'currency', 'planned_mode', 'provider', 'gateway_environment'))
        if currency not in CURRENCIES or mode not in PAYMENT_MODES or provider not in PAYMENT_PROVIDERS or environment not in ('Test', 'Live'):
            raise ValueError('Choose a supported payment setting.')
        values.update(currency=currency, planned_mode=mode, provider=provider, gateway_environment=environment,
                      gateway_enabled='gateway_enabled' in request.form, checkout_cta=field('checkout_cta', 80, True))
    elif scope == 'homepage':
        collection = field('featured_collection', 64)
        chosen = list(dict.fromkeys(request.form.getlist('featured_products')))
        if collection and not connection().execute('SELECT 1 FROM cms_collections WHERE slug=?', (collection,)).fetchone():
            raise ValueError('Select a valid featured collection.')
        if any(not connection().execute('SELECT 1 FROM cms_products WHERE code=? AND archived=0', (code,)).fetchone() for code in chosen):
            raise ValueError('Choose valid products to feature.')
        values.update(featured_collection=collection, featured_products=chosen)
    else:
        raise ValueError('Unknown settings section.')


def read_sections():
    positions = {}
    rows = []
    for key in SECTIONS:
        raw = field('position_' + key, 2, True)
        if not raw.isascii() or not raw.isdecimal() or not 1 <= int(raw) <= len(SECTIONS):
            raise ValueError(f'Give the sections distinct positions from 1 to {len(SECTIONS)}.')
        positions[key] = int(raw)
        content = {
            'heading': field('heading_' + key, 90, 'visible_' + key in request.form),
            'subtitle': field('subtitle_' + key, 1200),
            'cta': field('cta_' + key, 70),
            'url': web_url(field('url_' + key, 400), local=True),
            'media': image_id(field('media_' + key, 80)),
        }
        if key == 'hero':
            candidates = request.form.getlist('campaign_media')
            if len(candidates) > 16 or any(len(candidate) > 80 for candidate in candidates):
                raise ValueError('Choose up to 16 extra campaign photographs.')
            content['campaign_media'] = []
            content['campaign_framing'] = {}
            for index, candidate in enumerate([content['media'], *candidates]):
                if not candidate or candidate in content['campaign_framing']:
                    continue
                desktop = field(f'campaign_desktop_{index}', 20)
                mobile = field(f'campaign_mobile_{index}', 20)
                if desktop not in CAMPAIGN_FOCAL_POINTS or mobile not in CAMPAIGN_FOCAL_POINTS:
                    raise ValueError('Choose a listed campaign framing option.')
                content['campaign_framing'][candidate] = {
                    'desktop': desktop, 'mobile': mobile, 'caption': field(f'campaign_caption_{index}', 80),
                }
                if index:
                    content['campaign_media'].append(image_id(candidate))
        if bool(content['cta']) != bool(content['url']):
            raise ValueError(f'{SECTION_LABELS[key]} needs both a button label and a destination.')
        rows.append(('draft', key, positions[key], int('visible_' + key in request.form), json.dumps(content)))
    if len(set(positions.values())) != len(SECTIONS):
        raise ValueError('Each section needs a different position.')
    return rows


def read_navigation():
    labels = request.form.getlist('nav_label')
    urls = request.form.getlist('nav_url')
    if len(labels) != len(urls) or len(labels) > 10:
        raise ValueError('Use up to 10 navigation links.')
    output = []
    for label, path in zip(labels, urls):
        label, path = label.strip(), path.strip()
        if not label and not path:
            continue
        if not label or not path or len(label) > 35 or len(path) > 400:
            raise ValueError('Give each navigation item a label and a destination.')
        output.append(('draft', len(output), label, web_url(path, local=True)))
    return output


@studio.route('/admin/content', methods=['GET', 'POST'])
@studio.route('/admin/settings', methods=['GET', 'POST'])
@studio.route('/admin/payments', methods=['GET', 'POST'])
@studio.route('/admin/navigation', methods=['GET', 'POST'])
def site_editor():
    studio_only()
    db = connection()
    if request.method == 'POST':
        scope = request.form.get('scope', '')
        try:
            with db:
                db.execute('BEGIN IMMEDIATE')
                if scope == 'publish':
                    db.execute("""UPDATE cms_settings SET content=(SELECT content FROM cms_settings WHERE stage='draft')
                                  WHERE stage='live'""")
                    for table, columns in (('cms_sections', 'key,position,visible,content'),
                                           ('cms_navigation', 'position,label,destination')):
                        db.execute(f"DELETE FROM {table} WHERE stage='live'")
                        db.execute(f"INSERT INTO {table} SELECT 'live',{columns} FROM {table} WHERE stage='draft'")
                    audit('Published storefront', 'Site content')
                elif scope == 'navigation':
                    rows = read_navigation()
                    db.execute("DELETE FROM cms_navigation WHERE stage='draft'")
                    db.executemany('INSERT INTO cms_navigation VALUES (?,?,?,?)', rows)
                    audit('Saved navigation draft', 'Navigation')
                else:
                    values = json.loads(db.execute("SELECT content FROM cms_settings WHERE stage='draft'").fetchone()['content'])
                    parse_settings(scope, values)
                    db.execute("UPDATE cms_settings SET content=? WHERE stage='draft'", (json.dumps(values),))
                    if scope == 'homepage':
                        rows = read_sections()
                        db.execute("DELETE FROM cms_sections WHERE stage='draft'")
                        db.executemany('INSERT INTO cms_sections VALUES (?,?,?,?,?)', rows)
                    audit('Saved storefront draft', scope)
        except (ValueError, current_app.extensions['ayavi_integrity_error']) as error:
            flash(str(error), 'error')
        else:
            flash('Storefront published.' if scope == 'publish' else 'Draft saved. Preview before publishing.')
        return redirect(request.path, code=303)
    scope = request.path.rsplit('/', 1)[-1]
    return cms_page({'content': 'Homepage editor', 'settings': 'Store and SEO settings', 'payments': 'Payment planning',
                     'navigation': 'Navigation editor'}[scope], scope, draft=site_content('draft'),
                    labels=SECTION_LABELS, focal_points=CAMPAIGN_FOCAL_POINTS,
                    media=db.execute("SELECT id,title,folder FROM cms_library WHERE mime LIKE 'image/%' ORDER BY folder,title").fetchall(),
                    collections=db.execute('SELECT * FROM cms_collections ORDER BY name').fetchall(),
                    products=products('draft').values(), modes=PAYMENT_MODES, providers=PAYMENT_PROVIDERS, currencies=CURRENCIES)


@studio.get('/admin/preview')
def preview_home():
    studio_only()
    return current_app.extensions['ayavi_render_home']('draft')


@studio.get('/admin/preview/products/<code>')
def preview_product(code):
    studio_only()
    product = products('draft').get(code)
    if not product:
        abort(404)
    return current_app.extensions['ayavi_render_product'](product, preview=True)


@studio.get('/collections/<slug>')
def public_collection(slug):
    item = connection().execute('SELECT * FROM cms_collections WHERE slug=? AND visible=1', (slug,)).fetchone()
    if not item:
        abort(404)
    return current_app.extensions['ayavi_render_shop'](collection_page=item)


@studio.get('/about')
@studio.get('/policies/<policy>')
def public_information(policy=None):
    values = site_content()
    lookup = {'shipping': 'Shipping', 'returns': 'Returns', 'privacy': 'Privacy', 'terms': 'Terms'}
    if policy is None:
        title, body = f"About {values['brand']}", values['about']
    elif policy in lookup:
        title, body = lookup[policy], values[policy]
    else:
        abort(404)
    if not body:
        abort(404)
    return render_template('cms-info.html', title=title, body=body, about_page=policy is None)


def enquiry_is_open(product, settings):
    availability = product['availability']
    return (settings['store_open'] and availability != 'Coming soon'
            and (availability != 'Sold out' or settings['restock_enquiries']))


@studio.route('/enquire/<slug>', methods=['GET', 'POST'])
def prepare_enquiry(slug):
    catalogue = current_app.extensions['ayavi_catalog_only']
    if (request.method == 'POST') == catalogue:
        abort(405)
    settings = site_content()
    product = next((value for value in products().values() if value['slug'] == slug), None)
    if not product:
        abort(404)
    if not enquiry_is_open(product, settings):
        abort(403, 'Enquiries are not open for this piece.')
    if not catalogue:
        current_app.extensions['ayavi_limit']('cms-enquiry', request.remote_addr, 30)
    fields = request.args if catalogue else request.form
    sku = fields.get('sku', '')
    selected = next((variant for variant in product['variants'] if variant['sku'] == sku), None)
    raw_quantity = fields.get('quantity', '')
    if not selected or raw_quantity not in ('1', '2', '3', '4', '5'):
        abort(400, 'Select a listed size and colour and a quantity from 1 to 5.')
    quantity = int(raw_quantity)
    if product['availability'] == 'Available' and quantity > (selected['stock'] or 0):
        abort(400, 'That quantity isn’t available for this size and colour.')
    reference = None
    if not catalogue:
        nonce = fields.get('enquiry_nonce', '')
        if not re.fullmatch(r'[A-Za-z0-9_-]{20,60}', nonce):
            abort(400, 'Refresh the product page and try again.')
        signing_key = current_app.secret_key
        if isinstance(signing_key, str):
            signing_key = signing_key.encode()
        reference = 'IG-' + hmac.new(signing_key, json.dumps(
            [product['code'], sku, quantity, nonce]).encode(), hashlib.sha256).hexdigest()[:16].upper()
    product_path = url_for('piece_page', slug=slug)
    origin = current_app.extensions['ayavi_public_url'] or request.url_root.rstrip('/')
    price = product['sale_cents'] if product['sale_cents'] is not None else product['price_cents']
    message_lines = [f"Hello {settings['brand']},", '', f"Product: {product['name']}"]
    if product['fabric']:
        message_lines.append(f"Fabric: {product['fabric']}")
    message_lines += [f"SKU: {selected['sku']}", f"Size: {selected['size']}", f"Colour: {selected['color']}",
                      f"Quantity: {quantity}", f"Product link: {origin}{product_path}"]
    if price is not None:
        message_lines.append(f"Listed price per item: {money(price, settings['currency'])}")
    if reference:
        message_lines.append(f'Website enquiry: {reference}')
    request_text = ('Could you let me know if this piece will be restocked?' if product['availability'] == 'Sold out'
                    else 'Could you confirm availability, price and delivery?')
    message = '\n'.join([*message_lines, '', request_text, 'Thank you.'])
    if reference:
        with connection():
            connection().execute("""
                INSERT INTO cms_enquiries(id,code,product_name,sku,size,color,quantity,message)
                VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING
            """, (reference, product['code'], product['name'], selected['sku'], selected['size'],
                  selected['color'], quantity, message))
    return render_template('instagram-enquiry.html', product=product, message=message, reference=reference, product_path=product_path)


@studio.route('/admin/enquiries', methods=['GET', 'POST'])
def enquiries():
    studio_only()
    db = connection()
    if request.method == 'POST':
        status = request.form.get('status', '')
        reference = request.form.get('reference', '')
        notes = request.form.get('notes')
        if status not in ENQUIRY_STATES or (notes is not None and len(notes) > 1500):
            abort(400)
        with db:
            if not db.execute('UPDATE cms_enquiries SET status=? WHERE id=?', (status, reference)).rowcount:
                abort(404)
            if notes is not None:
                db.execute("""
                    INSERT INTO cms_enquiry_notes(enquiry_id,notes) VALUES (?,?)
                    ON CONFLICT(enquiry_id) DO UPDATE SET notes=excluded.notes, updated=CURRENT_TIMESTAMP
                """, (reference, notes.strip()))
            audit('Updated enquiry status', reference + ' · ' + status)
        flash('Enquiry status updated.')
        return redirect(url_for('cms.enquiries'), code=303)
    query, status, records = enquiry_records(200)
    return cms_page('Instagram enquiries', 'enquiries', records=records, statuses=ENQUIRY_STATES,
                    enquiry_query=query, enquiry_status=status, restock=connection().execute("""
                        SELECT i.email,i.created,r.name FROM cms_restock_interest i
                        LEFT JOIN cms_product_revisions r ON r.code=i.code AND r.stage='draft'
                        ORDER BY i.created DESC LIMIT 200
                    """).fetchall())


def enquiry_records(limit):
    query = request.args.get('q', '').strip()[:100]
    status = request.args.get('status', '')
    if status not in ENQUIRY_STATES:
        status = ''
    pattern = '%' + query.lower().replace('!', '!!').replace('%', '!%').replace('_', '!_') + '%'
    records = connection().execute("""
        SELECT e.*, COALESCE(n.notes, '') AS notes FROM cms_enquiries e
        LEFT JOIN cms_enquiry_notes n ON n.enquiry_id=e.id
        WHERE (?='' OR e.status=?) AND lower(e.id || ' ' || e.product_name || ' ' || e.sku) LIKE ? ESCAPE '!'
        ORDER BY e.created DESC, e.id DESC LIMIT ?
    """, (status, status, pattern, limit)).fetchall()
    return query, status, records


@studio.get('/admin/enquiries.csv')
def export_enquiries():
    studio_only()
    _, _, records = enquiry_records(5000)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(('Reference', 'Created (UTC)', 'Product', 'SKU', 'Size', 'Colour', 'Quantity', 'Source', 'Status', 'Internal notes'))
    for record in records:
        values = [record[key] for key in ('id', 'created', 'product_name', 'sku', 'size', 'color', 'quantity')]
        writer.writerow(map(csv_cell, [*values, 'Website to Instagram', record['status'], record['notes']]))
    return current_app.response_class(output.getvalue(), mimetype='text/csv',
                                      headers={'Content-Disposition': 'attachment; filename=ayavi-enquiries.csv'})


@studio.route('/admin/audience', methods=['GET', 'POST'])
def audience():
    studio_only()
    db = connection()
    if request.method == 'POST':
        current_app.extensions['ayavi_limit']('cms-audience', g.user['id'], 60)
        if request.form.get('confirm') != 'yes':
            abort(400, 'Confirm the removal first.')
        try:
            membership = field('membership', 20)
            email = field('email', 254, True)
            code = field('code', 80, True) if membership == 'restock' else ''
        except ValueError as error:
            abort(400, str(error))
        with db:
            if membership == 'newsletter':
                removed = db.execute('DELETE FROM subscribers WHERE email=?', (email,)).rowcount
            elif membership == 'restock':
                removed = db.execute('DELETE FROM cms_restock_interest WHERE code=? AND email=?', (code, email)).rowcount
            else:
                abort(400)
            if removed:
                audit('Removed subscription', membership)
        flash('Subscription removed.' if removed else 'This subscription is already absent.')
        return redirect(url_for('cms.audience'), code=303)

    query = request.args.get('q', '').strip()[:254]
    pattern = '%' + query.lower() + '%'
    newsletter = db.execute('SELECT email,created FROM subscribers WHERE lower(email) LIKE ? ORDER BY created DESC LIMIT 200',
                            (pattern,)).fetchall()
    restocks = db.execute("""
        SELECT i.email,i.code,i.created,r.name FROM cms_restock_interest i
        LEFT JOIN cms_product_revisions r ON r.code=i.code AND r.stage='draft'
        WHERE lower(i.email) LIKE ? OR lower(r.name) LIKE ? ORDER BY i.created DESC LIMIT 200
    """, (pattern, pattern)).fetchall()
    return cms_page('Subscriptions', 'audience', newsletter=newsletter, restocks=restocks, audience_query=query)
