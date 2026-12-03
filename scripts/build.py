"""Package AYAVI source, public media and handover documentation."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'dist' / 'AYAVI-storefront.zip'

source = [*ROOT.glob('*.py'), *ROOT.glob('*.js'), *ROOT.glob('*.html')]
source += [ROOT / name for name in (
    'style.css', 'requirements.txt', '.env.example', '.gitignore', '.dockerignore', 'Dockerfile', 'vercel.json',
    'supabase-root-ca.crt', 'IMPROVEMENTS.md', 'DESIGN-NOTES.md', 'assets/catalog/product-gallery.json',
)]
source.extend((ROOT / 'docs').glob('*.md'))
source.extend((ROOT / 'assets').glob('*-license.txt'))
release_directories = {
    'assets': {'.avif', '.gif', '.jpeg', '.jpg', '.mp4', '.png', '.svg', '.webm', '.webp', '.woff', '.woff2'},
    'scripts': {'.py', '.mjs'},
    'tests': {'.py', '.cjs'},
    '.github/workflows': {'.yaml', '.yml'},
}
for directory, suffixes in release_directories.items():
    root = ROOT / directory
    source.extend(path for path in root.rglob('*')
                  if path.is_file() and path.suffix in suffixes
                  and not any(part.startswith('.') for part in path.relative_to(root).parts))
OUTPUT.parent.mkdir(exist_ok=True)
with ZipFile(OUTPUT, 'w', ZIP_DEFLATED) as archive:
    for path in sorted(source):
        if path.resolve() != path:
            raise ValueError(f'Release files must be regular files inside the repository: {path}')
        archive.write(path, path.relative_to(ROOT))
with ZipFile(OUTPUT) as archive:
    assert archive.testzip() is None
    assert {'server.py', 'catalog.py', 'shop.html', 'requirements.txt', 'vercel.json',
            'IMPROVEMENTS.md', 'docs/OWNER-HANDOVER.md'} <= set(archive.namelist())
print(f'Built {OUTPUT} ({OUTPUT.stat().st_size:,} bytes)')
