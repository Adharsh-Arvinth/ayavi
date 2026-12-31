"""Verified product information from AYAVI's original collection posts."""

PRODUCTS = {
    'DgUCJYjkyoT': {
        'code': 'DgUCJYjkyoT', 'slug': 'vellai-pura', 'name': 'Vellai Pura',
        'fabric': 'Kota suit set', 'color': 'Ivory', 'category': 'Suit sets',
        'description': 'An ivory Kota suit styled with a patterned indigo dupatta.',
        'post_date': '2026-11-28', 'reel': 'DgUAh5Uztzh',
    },
    'Df909jZE3UU': {
        'code': 'Df909jZE3UU', 'slug': 'sevvanam', 'name': 'Sevvanam',
        'fabric': 'Tussar kurti set', 'color': 'Red', 'category': 'Kurti sets',
        'description': 'A bright red Tussar kurti set with a draped dupatta.',
        'post_date': '2026-11-20', 'reel': 'Df90fZHz4kC',
    },
    'Dfv5y0ak-ak': {
        'code': 'Dfv5y0ak-ak', 'slug': 'manjal-veyil', 'name': 'Manjal Veyil',
        'fabric': 'Chanderi suit set', 'color': 'Yellow', 'category': 'Suit sets',
        'description': 'A yellow Chanderi suit set with small floral embroidery.',
        'post_date': '2026-11-14', 'reel': 'Dfv4hnQTHmh',
    },
    'DgmFlECiJk4': {
        'code': 'DgmFlECiJk4', 'slug': 'vanam', 'name': 'Vanam',
        'fabric': 'Two-piece suit set', 'color': 'Burgundy', 'category': 'Suit sets',
        'description': 'A burgundy two-piece suit set for everyday wear, shown with a patterned drape. Made to fit, in sizes XXS to XXL.',
        'post_date': '2026-12-05', 'reel': 'DgmEQDxMNdA',
        'video': '/assets/instagram/DgmEQDxMNdA.mp4', 'availability': 'Made to order',
    },
    'Dg4GGlTE9wp': {
        'code': 'Dg4GGlTE9wp', 'slug': 'nizhal', 'name': 'Nizhal',
        'fabric': 'Chanderi two-piece set', 'color': 'Black', 'category': 'Suit sets',
        'description': 'A black two-piece Chanderi set styled with a patterned drape. Made to fit, in sizes XXS to XXL.',
        'post_date': '2026-12-12', 'reel': 'Dg4FZkNzJcc',
        'video': '/assets/instagram/Dg4FZkNzJcc.mp4', 'availability': 'Made to order',
    },
    'DhcLPo-pcBI': {
        'code': 'DhcLPo-pcBI', 'slug': 'anicham', 'name': 'Anicham',
        'fabric': 'Salwar set', 'color': 'Coral pink', 'category': 'Suit sets',
        'description': 'A coral-pink salwar set from AYAVI’s first Pongal collection, styled with a matching drape for festive occasions.',
        'post_date': '2026-12-31', 'reel': 'DhcKOqrMGS2',
        'availability': 'Available on enquiry', 'sizes': (),
    },
}
BY_SLUG = {product['slug']: product for product in PRODUCTS.values()}
PRODUCT_SIZES = ('XXS', 'XS', 'S', 'M', 'L', 'XL', 'XXL')
REQUEST_SIZES = ('Help me choose', *PRODUCT_SIZES, 'Custom measurements')
