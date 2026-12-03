# AYAVI product page design notes

## Baseline critique

1. [Product opening at 390 px](docs/audit/product-gallery/before-vellai-pura-390.jpg). The photo count looked interactive, but the portrait itself only opened a dialog. Customers could not swipe through the design on the page. The opening had a second, tilted backing that competed with the photograph.
2. [Product opening and enquiry at 768 px](docs/audit/product-gallery/before-sevvanam-768.jpg). Existing availability, sizing, contact and restock information had useful content and should keep its current wording and behavior. The photograph and the product story sat separately, so the image disappeared when the shopper reached details.
3. [Full product page at 1440 px](docs/audit/product-gallery/before-manjal-veyil-1440.jpg). “A closer look” repeated photographs already inside the viewer. The long uniform grid added scrolling without directing attention to floral embroidery, the drape or the silhouette.

## Direction and interaction handoff

Keep the Instrument Serif and DM Sans pairing, with paper ivory, evergreen and one antique-brass frame line. Use a single arch on the opening frame. A faint lattice and paper grain sit behind the media, clear of copy. Desktop holds the single image stage beside the scrolling product story. Tablet and mobile place a 4:5 stage first, with the existing enquiry bar on phones. The focus moves from the whole garment to cropped details and then to the remaining collection.

The resting stage shows the selected photograph, a counter and navigation. Direct touch and trackpad scrolling use the browser's momentum and snap points. Mouse dragging follows the pointer after a small movement threshold. Buttons and arrow keys move one frame. Opening a photograph preserves selection. The fullscreen viewer supports zoom, panning, navigation and Escape, and returns focus to the selected image when dismissed. A single image has no redundant navigation. With scripting disabled, native links expose every photograph in a static grid. Reduced motion keeps all information available and removes decorative movement.

The lower sequence uses three distinct crops per original design. Captions identify visible details in the vocabulary of the original descriptions. The template only shows a crop when its source still belongs to that product's current Studio gallery. Additional Studio images appear in gallery order.

## Skills and tools

Read the workspace copy of Anthropic's Frontend Design skill, Product Design Audit, Emil Kowalski's Gestures, the workspace Webapp Testing skill, and Superpowers testing and verification guidance. The requested critique, handoff, copy, accessibility, testing and review paths under `/mnt/skills` were unavailable. The equivalent here is a screenshot-based critique, this interaction specification, a copy and accessibility review against the actual page, Playwright and axe regression checks, and a final diff review. Local screenshot audit artifacts are saved in the requested repository folder. Motion uses native CSS and browser APIs under the existing same-origin CSP.

## Verification

The comparison uses original product pages from commit `3ba8879` and the redesigned gallery, captured in Chromium at 390, 768 and 1440 px for each of the three designs. The screenshots include the whole product page. [Before and after screenshots](docs/audit/product-gallery/)

| Product | Mobile performance | Initial transfer | Final accessibility | Final best practices |
| --- | --- | --- | --- | --- |
| Vellai Pura | 93 to 92 | 701 kB to 502 kB | 100 | 100 |
| Sevvanam | 94 to 93 | 554 kB to 449 kB | 100 | 100 |
| Manjal Veyil | 95 to 92 | 677 kB to 433 kB | 100 | 100 |

Initial transfer and performance met the requested budgets. The final measured lab LCP range was 3.01–3.18 s. Layout shift measured about 0.0002 on each page. The isolated product script is approximately 4.5 kB gzipped. [Mobile Lighthouse run data](docs/audit/product-gallery/lighthouse-mobile.json)

The new Playwright suite ran at all three widths and tested native horizontal and vertical touch movement, mouse drag, horizontal wheel, arrow keys, thumbnail jumps, zoom with two contacts and double-tap, image panning, synchronized modal position and focus, reduced-motion layouts, scroll reveals and the static no-script gallery. Axe found zero violations on all three products at 390 and 1440 px. The existing storefront browser suite, 20 Python tests, Python compilation and JavaScript syntax checks passed. The Studio fixture confirmed media ordering and the single-image state. Gesture verification used Chromium emulation. Physical Android and iOS devices and Safari were unavailable.

The three editorial sequences use manually chosen crops of original brand assets, so new Studio media enters the full gallery immediately but requires approved crop coordinates and captions to appear in “In detail”. The lowest-resolution originals are kept at their native width. The architectural lattice and fine grain are a single local SVG. There are no new client dependencies.
