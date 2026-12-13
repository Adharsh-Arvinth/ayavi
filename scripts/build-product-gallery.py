"""Generate gallery images and editorial crops from AYAVI's catalog photography."""
import argparse
import json
from pathlib import Path
import sys

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from catalog import PRODUCTS

OUTPUT = ROOT / 'assets/catalog/product-gallery'
WIDTHS = (480, 640, 800, 1200)
# Each box is a fraction of the source width and height.
DETAILS = {
    'DgUCJYjkyoT': (
        ('01', (.49, .40, .74, .74), 'Patterned indigo dupatta'),
        ('05', (.36, .30, .72, .92), 'Indigo dupatta drape'),
        ('02', (.31, .14, .77, .98), 'Ivory Kota silhouette'),
    ),
    'Df909jZE3UU': (
        ('02', (.33, .29, .83, .76), 'Red Tussar in detail'),
        ('04', (.42, .36, .82, .88), 'Draped red dupatta'),
        ('06', (.29, .22, .77, .98), 'Red Tussar silhouette'),
    ),
    'Dfv5y0ak-ak': (
        ('03', (.27, .25, .73, .69), 'Floral embroidery on yellow Chanderi'),
        ('01', (.39, .39, .77, .80), 'Yellow dupatta drape'),
        ('09', (.30, .19, .77, .99), 'Yellow Chanderi silhouette'),
    ),
    'DgmFlECiJk4': (
        ('06', (.37, .32, .77, .62), 'Vanam neckline and burgundy fabric'),
        ('07', (.57, .36, .88, .78), 'Patterned drape worn with Vanam'),
    ),
}
ORDER_PHOTOS = {
    'DgUCJYjkyoT': ('01', (0, .0625, 1, 1), 'Standing portrait in an ivory Kota kurta and patterned indigo dupatta'),
    'Df909jZE3UU': ('06', (0, .0375, 1, .975), 'Standing portrait in a red Tussar kurta with a draped dupatta'),
    'Dfv5y0ak-ak': ('09', (0, .05625, 1, .99375), 'Standing portrait in a yellow Chanderi suit with floral embroidery'),
}
FABRIC_DETAILS = {
    'DgmFlECiJk4': ('07', (.49, .62, .76, .8225), 'Vanam’s patterned drape beside the burgundy fabric'),
    'Dfv5y0ak-ak': ('01', (.38, .60, .76, .885), 'Embroidered yellow Chanderi dupatta and scalloped edge'),
}


def variant_set(image, stem, widths, formats, profile):
    variants = {}
    for file_format, quality in formats:
        suffix = file_format.lower()
        candidates = []
        for width in sorted({min(size, image.width) for size in widths}):
            size = (width, round(width * image.height / image.width))
            preview = image.resize(size, Image.Resampling.LANCZOS)
            path = OUTPUT / f'{stem}-{width}.{suffix}'
            preview.save(path, format=file_format, quality=quality, icc_profile=profile)
            candidates.append((f'/{path.relative_to(ROOT).as_posix()}', width))
        variants[suffix] = candidates
    return variants


def crop_variants(code, entry, suffix, widths):
    number, box, caption = entry
    source = ROOT / 'assets/instagram' / f'{code}-{number}.webp'
    with Image.open(source) as original:
        image = ImageOps.exif_transpose(original).convert('RGB')
        left, top, right, bottom = box
        cropped = image.crop((round(left * image.width), round(top * image.height),
                              round(right * image.width), round(bottom * image.height)))
        variants = variant_set(cropped, f'{code}-{suffix}', widths, [('WEBP', 79), ('AVIF', 52)],
                               original.info.get('icc_profile'))
    return {**variants, 'source': f'/{source.relative_to(ROOT).as_posix()}', 'caption': caption,
            'width': cropped.width, 'height': cropped.height}


def build(codes):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    posts = {
        post['path']: post for post in json.loads(
            (ROOT / 'instagram.js').read_text().removeprefix('const instagramPosts = ').strip().removesuffix(';')
        )
    }
    manifest_path = OUTPUT.parent / 'product-gallery.json'
    manifest = (json.loads(manifest_path.read_text()) if codes and manifest_path.exists()
                else {'photos': {}, 'details': {}, 'order': {}, 'fabric': {}})
    for code in codes or PRODUCTS:
        product = PRODUCTS[code]
        photos = posts[f'p/{code}']['images'] + posts[f"reel/{product['reel']}"]['images'][:1]
        for original, *_ in photos:
            source = ROOT / original.lstrip('/')
            with Image.open(source) as original_image:
                image = ImageOps.exif_transpose(original_image).convert('RGB')
                profile = original_image.info.get('icc_profile')
                photoset = variant_set(image, source.stem, WIDTHS, [('WEBP', 76), ('AVIF', 48)], profile)
                photoset['thumb'] = variant_set(image, source.stem, (96,), [('WEBP', 72)], profile)['webp'][0][0]
                manifest['photos'][f'/{source.relative_to(ROOT).as_posix()}'] = photoset
        manifest['details'][code] = [crop_variants(code, entry, f'detail-{index}', (480, 800))
                                     for index, entry in enumerate(DETAILS.get(code, ()), 1)]
        if code in ORDER_PHOTOS:
            manifest['order'][code] = crop_variants(code, ORDER_PHOTOS[code], 'order', (240, 480, 800))
        if code in FABRIC_DETAILS:
            manifest['fabric'][code] = crop_variants(code, FABRIC_DETAILS[code], 'fabric', (240, 480))
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--product', action='append', choices=PRODUCTS, help='Rebuild photos for this product code')
    build(parser.parse_args().product)
