"""Vercel entry point for the public catalog."""
import os
import tempfile

catalog_data = tempfile.TemporaryDirectory(prefix='ayavi-catalog-')
os.environ['AYAVI_DATA'] = catalog_data.name
os.environ['AYAVI_CATALOG_ONLY'] = '1'

from server import app  # noqa: E402, F401
