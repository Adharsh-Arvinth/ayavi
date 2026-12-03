# AYAVI design and storefront notes

The earlier storefront paired brand copy with an arched image carousel, then led straight to a studio enquiry. The website already had working customer accounts, private studio access, SQLite, and a server-rendered lookbook. Its original Instagram product photographs and the elephant mark carry the identity. The upgrade keeps those assets and gives the editorial campaign, collection browsing, and request checkout their own page hierarchy.

The visual system uses AYAVI’s evergreen, unbleached paper and marigold. Instrument Serif leads campaign and product titles. DM Sans handles navigation, fit choices and order details. The campaign pairs an oversized headline with a layered photograph; the gallery and checkout use lighter backgrounds so product descriptions, size selection and form states are easy to scan. Mobile uses a compact campaign, two-column catalog, a collapsible filter panel, and a single-column checkout.

The home campaign reveals the designs and product cards reveal alternate views. Motion uses CSS perspective and opacity with progressive enhancement. The catalog remains readable if JavaScript is unavailable.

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

## Product photography

- Use a single stage for full photographs in Studio gallery order. Use square, flat frames with a paper backdrop when the aspect ratios differ. A fine marigold keyline marks a hovered or focused photograph while the original stays still.
- At desktop widths above 800 px, keep the stage sticky through the product story and details. Use a compact progress line below the gallery. Below that width, put the stage above the story. At 620 px and below, use full-width 4:5 photographs and the existing fixed enquiry bar.
- Use native horizontal snap scrolling for touch and trackpad. On pointer and keyboard devices, provide drag, arrow-key navigation, previous and next controls, a live position counter and labeled thumbnail buttons. A single image has only its original-image link. No photograph rotates automatically.
- Open the full-image dialog from a deliberate tap or click. Keep its position in sync with the stage. Preserve native modal focus and Escape, return focus to the selected image, and support pinch, double-tap and pan in the viewer. Render a static grid with ordinary image links when scripts are disabled.
- Use one editorial crop once per “In detail” entry. Build against the known originals and caption the visible textile, drape and shape. A crop only renders if the source remains in that product's Studio gallery. For products without approved crops, the product story and original gallery still work.
- Keep animation keyed to interaction. Use a short photographic dissolve on explicit navigation and a view-timeline reveal on editorial content. The IntersectionObserver fallback leaves text visible throughout. Honor reduced motion for scrolling, reveals and progress.
- Keep the first responsive AVIF source high priority. Other slides use lazy loading and are attached as they approach the stage or are selected. Full-resolution files load from the original image links and zoom viewer. Studio uploads use their existing media endpoint until a responsive variant is available.

Regenerate checked-in derivatives with `python scripts/build-product-gallery.py` using the pinned Pillow dependency. The script emits responsive AVIF and WebP widths up to the source dimensions and keeps the original files intact. [Critique and interaction notes](../DESIGN-NOTES.md)

## Reproduce product gallery checks

Run the Flask site with an isolated SQLite directory and install Playwright and axe in a separate test environment. Set `AYAVI_TEST_ORIGIN`, `AYAVI_PLAYWRIGHT`, `AYAVI_CHROMIUM` and `AYAVI_AXE` if dependencies are outside the repository, then run `node tests/product-gallery.cjs`. The test uses real Chromium touch events, pointer drag, horizontal wheel, keyboard, the original image link with JavaScript disabled, and the modal's zoom and focus behavior. Test storefront transactions only against isolated data.

## Campaign and shopping system

The campaign pairs an uncropped original portrait with a single headline and a collection link on paper ivory. On wide screens, a smaller photograph of the same piece adds context or shows textile detail. On phones, the portrait leads and the secondary photograph keeps its lightweight fallback. Assistive technology can read the product name or owner-written caption. The frame holds its dimensions while the next decoded composition dissolves in over 1,100 ms. Rotation starts automatically every five seconds when visible. The motion control appears on keyboard focus. Reduced-motion and no-script visitors have a still composition. Responsive portrait candidates include the original file at its native resolution.

The featured edit uses one card per selected design. The separate fabric chapters pair a wider styling photograph with a crop of real textile detail. Desktop keeps the chapter navigational rail in view while the photographs advance with normal scrolling. Only image layers move, leaving the headings and links readable. Browsers without view timelines get the static composition. Flower embroidery, weave and drape descriptions are drawn from AYAVI’s approved product material and media.

The shop combines GET fabric links, a small search/sort disclosure, a result count and published collection links. The browser enhances only the fabric chips and clear-filter links. Search forms and saved-design writes retain their existing server submission behavior. One larger lead card and two companion cards resolve the three-item mobile grid. Secondary views use horizontal snap scrolling on touch and a deliberate keyboard-accessible Alternate view control on desktop.

Studio's Homepage form edits the campaign, featured selection, fabric chapter heading and image, story, enquiry and banner. In the campaign, choose a lead image and ordered follow-ups, then set desktop and mobile framing and an optional caption for each photograph. Preview the draft at both sizes before publishing. Without a configured sequence, the campaign uses one photograph per featured design. Subscription management is separate from enquiry status and from any future email-delivery system.
