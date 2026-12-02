"""Build a source release that cannot include SQLite data or secrets."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'dist' / 'AYAVI-storefront.zip'

source = [*ROOT.glob('*.py'), *ROOT.glob('*.js'), *ROOT.glob('*.html')]
source += [ROOT / name for name in (
    'style.css', 'requirements.txt', '.env.example', '.gitignore', '.dockerignore', 'Dockerfile', 'vercel.json',
    'supabase-root-ca.crt',
)]
for directory in ('assets', 'docs', 'scripts', 'tests', '.github'):
    source.extend(path for path in (ROOT / directory).rglob('*')
                  if path.is_file() and '__pycache__' not in path.parts)
OUTPUT.parent.mkdir(exist_ok=True)
with ZipFile(OUTPUT, 'w', ZIP_DEFLATED) as archive:
    for path in sorted(source):
        archive.write(path, path.relative_to(ROOT))
with ZipFile(OUTPUT) as archive:
    assert archive.testzip() is None
    assert {'server.py', 'catalog.py', 'shop.html', 'requirements.txt', 'vercel.json'} <= set(archive.namelist())
print(f'Built {OUTPUT} ({OUTPUT.stat().st_size:,} bytes)')
