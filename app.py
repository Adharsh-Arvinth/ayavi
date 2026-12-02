"""Vercel entry point. Writable features require a durable database."""
import os
import tempfile

catalog_data = tempfile.TemporaryDirectory(prefix='ayavi-catalog-')
os.environ['AYAVI_DATA'] = catalog_data.name
if not os.environ.get('AYAVI_DATABASE_URL'):
    os.environ['AYAVI_CATALOG_ONLY'] = '1'

from server import app  # noqa: E402, F401

if os.environ.get('VERCEL') == '1':
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
