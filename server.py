import hashlib
import hmac
import io
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time

from flask import Flask, abort, flash, g, redirect, render_template, request, send_from_directory, session, url_for
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.security import check_password_hash, generate_password_hash

ROOT = Path(__file__).resolve().parent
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
    SECRET_KEY=private_secret('session-key'),
    SESSION_COOKIE_NAME='ayavi_session',
    SESSION_COOKIE_SECURE=os.environ.get('AYAVI_LOCAL_HTTP') != '1',
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    PERMANENT_SESSION_LIFETIME=8 * 60 * 60,
    MAX_CONTENT_LENGTH=10 * 1024 * 1024,
)
DESIGNS = {
    'DgUCJYjkyoT': 'Vellai Pura',
    'Df909jZE3UU': 'Sevvanam',
    'Dfv5y0ak-ak': 'Manjal Veyil',
    'custom': 'Custom piece',
}
PIECES = {
    'vellai-pura': ('DgUCJYjkyoT', 'Kota suit set'),
    'sevvanam': ('Df909jZE3UU', 'Tussar kurti set'),
    'manjal-veyil': ('Dfv5y0ak-ak', 'Chanderi suit set'),
}
COLLECTION_REELS = {
    'DgUCJYjkyoT': 'DgUAh5Uztzh',
    'Df909jZE3UU': 'Df90fZHz4kC',
    'Dfv5y0ak-ak': 'Dfv4hnQTHmh',
}
SIZES = ('Help me choose', 'XXS', 'XS', 'S', 'M', 'L', 'XL', 'XXL', 'Custom measurements')
STATES = ('Submitted', 'Under review', 'Confirmed', 'In production', 'Dispatched', 'Closed')
DUMMY_PASSWORD = generate_password_hash(secrets.token_urlsafe(32))
BASE_POSTS = json.loads((ROOT / 'instagram.js').read_text().removeprefix('const instagramPosts = ').strip().removesuffix(';'))
Image.MAX_IMAGE_PIXELS = 24_000_000

def db():
    if 'database' not in g:
        g.database = sqlite3.connect(PRIVATE / 'ayavi.sqlite3', timeout=10)
        g.database.row_factory = sqlite3.Row
        g.database.execute('PRAGMA foreign_keys = ON')
    return g.database

@app.teardown_appcontext
def close_db(error):
    if 'database' in g:
        g.database.close()

with app.app_context():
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
        CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
            expires INTEGER NOT NULL
        );
    """)
    if not db().execute("SELECT 1 FROM users WHERE role='admin'").fetchone():
        private_secret('admin-setup-code.txt')

@app.before_request
def load_user():
    g.user = None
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
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
        "object-src 'none'; frame-ancestors 'self'; base-uri 'none'; form-action 'self'"
    )
    if request.endpoint == 'home':
        response.headers['Cache-Control'] = 'no-cache'
    elif not request.path.startswith(('/assets/', '/media/')):
        response.headers['Cache-Control'] = 'no-store'
    return response

@app.context_processor
def template_values():
    if 'csrf' not in session and request.endpoint not in ('home', 'piece_page'):
        session['csrf'] = secrets.token_urlsafe(32)
    return {'csrf': session.get('csrf'), 'designs': DESIGNS, 'sizes': SIZES, 'states': STATES}

def limit(scope, key, maximum):
    bucket = int(time.time() // 900)
    fingerprint = hashlib.sha256(f'{scope}:{key}'.encode()).hexdigest()
    conn = db()
    with conn:
        conn.execute('DELETE FROM rate_limits WHERE bucket < ?', (bucket - 1,))
        row = conn.execute("""
            INSERT INTO rate_limits VALUES (?, ?, 1)
            ON CONFLICT(key) DO UPDATE SET attempts=CASE WHEN bucket=excluded.bucket THEN attempts+1 ELSE 1 END,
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
    revoke_session()
    session.clear()
    session.permanent = True
    session.update(sid=secrets.token_urlsafe(32), version=version, csrf=secrets.token_urlsafe(32))
    now = int(time.time())
    with db():
        db().execute('DELETE FROM sessions WHERE expires<=?', (now,))
        db().execute('INSERT INTO sessions VALUES (?,?,?)',
                     (session_hash(), user_id, now + 8 * 60 * 60))

def after_sign_in():
    return url_for('order_page', design=request.form.get('design', '')) if request.form.get('next') == 'order' else url_for('profile')

def render_account(title, view, **values):
    return render_template('account.html', title=title, view=view, **values)

def admin_only():
    if not g.user or g.user['role'] != 'admin':
        abort(404)

def admin_exists():
    return db().execute("SELECT 1 FROM users WHERE role='admin'").fetchone()

@app.get('/')
@app.get('/index.html')
def home():
    pieces_by_code = {code: (slug, fabric) for slug, (code, fabric) in PIECES.items()}
    return render_template('index.html', posts=lookbook_posts(),
                           pieces_by_code=pieces_by_code)

@app.get('/assets/<path:name>')
def assets(name):
    return send_from_directory(ROOT / 'assets', name)

@app.get('/<any("style.css","app.js","collection.js","order.js","photo-viewer.js","AYAVI-website.zip","ayavi-catalog-images.zip"):name>')
def public_file(name):
    return send_from_directory(ROOT, name)

def lookbook_posts():
    posts = {post['path']: post for post in BASE_POSTS}
    collection = {}
    for code, reel in COLLECTION_REELS.items():
        post = posts[f'p/{code}']
        cover = posts[f'reel/{reel}']['images'][0]
        collection[code] = {
            **post,
            'images': [*post['images'], [*cover[:3], f"{DESIGNS[code]} campaign still"]],
        }
    uploads = db().execute('SELECT id,design,alt,width,height FROM photos ORDER BY rowid DESC')
    for photo in uploads:
        collection[photo['design']]['images'].append(
            [url_for('media', photo_id=photo['id']), photo['width'], photo['height'], photo['alt']]
        )
    return list(collection.values())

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
        return redirect(url_for('admin_dashboard' if admin else 'profile'))
    if request.method == 'POST':
        limit('login-network', request.remote_addr, 60)
        email = email_field()
        limit('login-email', email, 10)
        password = request.form.get('password', '')
        user = db().execute('SELECT * FROM users WHERE email=? AND role=?',
                            (email, 'admin' if admin else 'customer')).fetchone()
        if len(password) <= 128 and check_password_hash(user['password'] if user else DUMMY_PASSWORD, password) and user:
            sign_in(user['id'], user['version'])
            return redirect(url_for('admin_dashboard') if admin else after_sign_in(), code=303)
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
                cursor = db().execute('INSERT INTO users(name,email,password) VALUES (?,?,?)',
                                      (name, email, generate_password_hash(password)))
        except sqlite3.IntegrityError:
            flash('Could not create an account with that email. Try signing in.')
        else:
            sign_in(cursor.lastrowid)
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
    return render_account('Your profile', 'profile', orders=rows)

app.add_url_rule('/sign-in', endpoint='login_public', build_only=True)

@app.get('/pieces/<slug>')
def piece_page(slug):
    if slug not in PIECES:
        abort(404)
    code, fabric = PIECES[slug]
    post = next(post for post in lookbook_posts() if post['path'] == f'p/{code}')
    return render_template('piece.html', code=code, name=DESIGNS[code], fabric=fabric, images=post['images'], post=post)

@app.route('/order.html', methods=['GET', 'POST'])
def order_page():
    if request.method == 'POST':
        if not g.user or g.user['role'] != 'customer':
            abort(403)
        limit('order', g.user['id'], 20)
        design, size = field('piece', 32), field('size', 32)
        if design not in DESIGNS or size not in SIZES:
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
    selected = picked if picked in DESIGNS else next(iter(DESIGNS))
    return render_template('order.html', submission=secrets.token_urlsafe(24), selected=selected, pieces=PIECES)


@app.route('/studio-admin/setup', methods=['GET', 'POST'])
def setup_admin():
    if admin_exists():
        abort(404)
    if request.method == 'POST':
        limit('admin-setup', request.remote_addr, 10)
        code = field('code', 100)
        expected = private_secret('admin-setup-code.txt')
        if not hmac.compare_digest(code.encode(), expected.encode()):
            abort(403, 'Setup code did not match.')
        conn = db()
        with conn:
            conn.execute('BEGIN IMMEDIATE')
            if admin_exists():
                abort(404)
            try:
                cursor = conn.execute("INSERT INTO users(name,email,password,role) VALUES (?,?,?,'admin')",
                                      (field('name', 100), email_field(), generate_password_hash(new_password())))
            except sqlite3.IntegrityError:
                abort(400, 'Use a separate email address for the studio account.')
        (PRIVATE / 'admin-setup-code.txt').unlink(missing_ok=True)
        sign_in(cursor.lastrowid)
        return redirect(url_for('admin_dashboard'), code=303)
    return render_account('Set up the studio account', 'setup')

@app.get('/studio-admin')
def admin_dashboard():
    admin_only()
    rows = db().execute("""
        SELECT orders.*,users.name,users.email FROM orders
        JOIN users ON users.id=orders.user_id ORDER BY orders.id DESC
    """).fetchall()
    photos = db().execute('SELECT id,design,alt FROM photos ORDER BY rowid DESC').fetchall()
    return render_account('Studio dashboard', 'admin', orders=rows, photos=photos)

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
    if design not in DESIGNS or design == 'custom' or not upload:
        abort(400, 'Choose a design and an image file.')
    try:
        with Image.open(upload.stream, formats=('JPEG', 'PNG', 'WEBP')) as source:
            if source.width * source.height > Image.MAX_IMAGE_PIXELS:
                abort(400, 'Use an image smaller than 24 megapixels.')
            image = ImageOps.exif_transpose(source).convert('RGB')
            image.thumbnail((1440, 1440))
            encoded = io.BytesIO()
            image.save(encoded, 'WEBP', quality=88)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError):
        abort(400, 'Upload a valid JPG, PNG, or WebP image.')
    with db():
        db().execute('INSERT INTO photos VALUES (?,?,?,?,?,?)',
                     (secrets.token_hex(16), design, alt, image.width, image.height, encoded.getvalue()))
    flash('Photo added to the public lookbook.')
    return redirect(url_for('admin_dashboard') + '#photos', code=303)

@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(413)
@app.errorhandler(429)
def show_error(error):
    message = 'Photos must be smaller than 10 MB.' if error.code == 413 else error.description
    return render_account(str(error.code), 'error', error_message=message), error.code

if __name__ == '__main__':
    from waitress import serve
    serve(app, host='0.0.0.0', port=int(os.environ.get('AYAVI_PORT', '3000')), max_request_body_size=11 * 1024 * 1024)
