"""Generate responsive previews from the site's original Instagram WebP assets."""
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
output = ROOT / 'assets/catalog/thumbnails'
output.mkdir(parents=True, exist_ok=True)

for source in sorted((ROOT / 'assets/instagram').glob('*.webp')):
    with Image.open(source) as image:
        if image.width <= 480:
            continue
        preview = ImageOps.exif_transpose(image).convert('RGB')
        preview.thumbnail((480, 1600), Image.Resampling.LANCZOS)
        preview.save(output / source.name, format='WEBP', quality=78, method=6,
                     icc_profile=image.info.get('icc_profile'))

for code in ('Df909jZE3UU', 'Dfv5y0ak-ak'):
    source = ROOT / 'assets/instagram' / f'{code}-01.webp'
    with Image.open(source) as image:
        for width in (480, 800):
            cover = ImageOps.exif_transpose(image).convert('RGB')
            cover.thumbnail((width, 1600), Image.Resampling.LANCZOS)
            cover.save(output.parent / f'{code}-01-{width}.avif', format='AVIF', quality=56,
                       icc_profile=image.info.get('icc_profile'))
