# AYAVI design and storefront notes

The earlier storefront paired brand copy with an arched image carousel, then led straight to a studio enquiry. The website already had working customer accounts, private studio access, SQLite, and a server-rendered lookbook. Its original Instagram product photographs and the elephant mark carry the identity. The upgrade keeps those assets and gives the editorial campaign, collection browsing, and request checkout their own page hierarchy.

The visual system uses AYAVI’s evergreen, unbleached paper and marigold. Instrument Serif leads campaign and product titles. DM Sans handles navigation, fit choices and order details. The campaign pairs an oversized headline with a layered photograph; the gallery and checkout use lighter backgrounds so product descriptions, size selection and form states are easy to scan. Mobile uses a compact campaign, two-column catalog, a collapsible filter panel, and a single-column checkout.

The first photo appears immediately on mobile. The home campaign reveals each design once, product pages unfold into depth, and product cards reveal alternate views. The photo viewer supports keyboard arrows, touch swipes, and zoom. Motion uses CSS perspective and opacity with progressive enhancement. There are no garment meshes to justify a WebGL download, and all navigational and transactional controls work without WebGL. The catalog remains readable if JavaScript is unavailable.

## Reference principles

For the commercial refinement, use a consistent reading measure and deliberate space between content groups. `style.css` centralizes the page width and gutter, type and spacing, focus ring, motion timing, and control targets alongside AYAVI's existing palette and typography. The storefront uses the original photography and a restrained hierarchy. The Studio uses the same typography without campaign motion.

- Apple’s image-led hierarchy and the clear shop entry points used by Nike and Adidas informed how product information and actions are grouped. [Apple](https://www.apple.com/) · [Nike](https://www.nike.com/) · [Adidas](https://www.adidas.com/)
- Zara’s editorial layouts, COS’s whitespace, Fear of God’s measured typography, and ARKET’s category structure inform predictable grids and concise copy. [Zara](https://www.zara.com/) · [COS](https://www.cos.com/) · [Fear of God](https://fearofgod.com/) · [ARKET](https://www.arket.com/)
- Raw Mango, Nicobar, and Sabyasachi inform the textile-led story hierarchy and independent editorial voice. Claims on AYAVI stay grounded in its own products and owner-approved information. [Raw Mango](https://rawmango.com/pages/raw-mango) · [Nicobar](https://www.nicobar.com/) · [Sabyasachi](https://sabyasachi.com/collections)

- Nike and adidas put campaign imagery ahead of secondary content and keep collection and bag entry points close. AYAVI uses one clear collection link and a bag link visible on touch layouts. [Nike](https://www.nike.com/) · [adidas](https://www.adidas.com/)
- Apple’s headline-and-image hierarchy and Fear of God’s editorial collection framing informed the pared-back hero. [Apple](https://www.apple.com/) · [Fear of God](https://fearofgod.com/)
- Zara and ARKET informed restrained listing typography and scannable catalog entry points. Stone Island’s material-led presentation reinforced labeling the Kota, Tussar and Chanderi sets with the terms AYAVI actually published. [Zara India](https://www.zara.com/in/) · [ARKET](https://www.arket.com/en-ww/women/) · [Stone Island](https://www.stoneisland.com/en-gb/about-us.html)
- The creative portfolio references and Awwwards-related fashion case studies informed short, deliberate perspective reveals and the separation of shopping controls from expressive motion. [They Call Me Giulio](https://www.theycallmegiulio.com/) · [Bryant Codes Art](https://bryantcodes.art/) · [DICH fashion case study](https://www.commarts.com/webpicks/dich-fashion)

## Commerce behavior

Collection search accepts product, color and fabric terms, provides product-name suggestions, and supports category, color, listed size and sorting. The catalog is in `catalog.py`. Saved designs persist in the browser for guests and are merged into a signed-in account. The request bag supports quantities and removal. Guests receive a private tracking code, while signed-in customers also see the request in their order history. Both the new requests and earlier enquiries appear in the studio dashboard. The studio can add images, edit status, manage its profile, and review contact and newsletter submissions.

Price filtering, coupons, purchasable variants, and paid checkout require merchant prices, stock information and terms. The site only requests availability for the three designs that AYAVI marked sold out. Product color names describe the original items and imply no additional variants.
