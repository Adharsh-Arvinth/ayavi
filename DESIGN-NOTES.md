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
