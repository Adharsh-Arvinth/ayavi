# AYAVI storefront and commercial release

## Executive summary and baseline

The starting revision was `9a2055f` on the local commercial-review branch. It already contained Flask and Jinja, PostgreSQL with a SQLite fallback, the Studio draft/publish workflow, account and order controls, guest Instagram enquiries, reduced-motion campaign controls, product AVIF covers, and responsive gallery previews. The original three designs remain sold out. Missing prices and marketing content require owner input.

`docs/SECURITY.md` and `docs/DEPLOYMENT.md` describe the security controls and hosting boundary. Development uses fresh local test data or the local synthetic PostgreSQL service. Live AYAVI routes are read-only audit inputs. This branch is local.

## Phase checklist

| Phase | Status | Acceptance checks |
| --- | --- | --- |
| 0 · Audit | Verified | Baseline tests, route captures, network and lab metrics |
| 1 · Conversion | Verified | Restock consent and deduplication, size/price guidance, request links |
| 2 · Design system | Implemented | AYAVI tokens and reference principles |
| 3 · Storefront | Verified with scope deferred | Layout, discovery, motion and native fallback. The separate gallery pass is deferred. |
| 4 · Studio | Verified | Owner editing and publishing on isolated data |
| 5 · Performance | Implemented | Validated caching and cache isolation, local metrics |
| 6 · SEO | Verified locally | Explicit opt-in, accurate structured data and indexable sitemap |
| 7 · Accessibility | Verified in Chromium | Representative widths, focus, axe and reduced motion |
| 8 · Security and QA | Verified locally | Authorization, CSRF, checkout regression, database compatibility |
| 9 · Visual and lab review | Verified with targets outstanding | Before/after screenshots and measurements |
| 10 · Packaging | Verified locally | Owner guide, deployment guide, validated archive and local Git log |

## Decisions needed

- Approve production indexing, commercial hosting, domain and ownership arrangements, and any future payment mode.
- Approve when sold-out designs can accept custom or restock requests. Select any email delivery provider and define data retention and deletion procedures.

## Content needed

- Approved prices and sale prices, availability and stock, dispatch timing, size chart and garment measurements, product descriptions, textile and care details.
- Approved About, founder and team information, campaign photography, contact email or WhatsApp, shipping and exchange terms, returns, privacy and legal disclosures.

## Operational release gates

Verify commercial hosting eligibility, a backup and restore rehearsal, account recovery, owner MFA, and approved data and privacy policies before a commercial launch. The local demonstration uses synthetic data. Payments remain inactive.

## Implementation matrix

| Area | Starting point | Candidate | Evidence and limitations |
| --- | --- | --- | --- |
| Product data | Optional prices and variant stock, but no unknown-stock state or owner-managed dispatch range | Preserves integer minor units, adds absence of stock data distinct from zero, dispatch and measurements across drafts and publication | `cms.py`, `admin-cms.html`, `piece.html`; synthetic pricing, stock and publish tests. Owner approval is needed for actual values. |
| Restocks and fit | Instagram and protected website enquiries | Account-free restock interest in database mode, with separate per-product consent and uniqueness. Native size guide plus focus-restoring dialog. | `server.py`, `size-guide.html`, `piece.html`; no claim of email delivery. No-JavaScript forms and guide tested. |
| Discovery | Working shop filters and featured campaign | Compact current-catalogue filters, header search and counts, consistent related cards, editorial photographs and keyboard-aware mobile navigation | `shop.html`, `index.html`, `navigation.js`; Chromium and GET filtering. |
| Owner | Drafts, publishing, uploads, enquiries | Media search and dimensions, optional public copy, publish timestamp, private restock inbox | `cms.py`, `admin-cms.html`, `admin-settings.html`; isolated Studio publish and upload scenario. Archive remains the safe product removal operation. |
| Performance | Responsive image previews and revalidation | Validated immutable CSS/JS versions, cookie-free catalogue homepage caching, native responsive editorial images | `server.py`, `style.css`, photo templates; authenticated state isolation and static response tests. Original image and font URLs are still mutable and revalidated. |
| SEO | Public origin implied indexability | Explicit opt-in, canonical collection page, full image arrays, approved price and availability offers, breadcrumbs, expanded sitemap | `server.py`, `seo.html`, route templates; synthetic production mode only, live indexing left as-is. |
| Security | Sessions, protected Studio, CSRF, trusted file decoding | Reuses the existing security controls for restocks, CMS fields and cache eligibility | Unit and isolated PostgreSQL tests. Backup, account recovery, MFA, a production security review, and retention operations remain business and operational gates. |

## Deferred product gallery

The subsequent swipeable product gallery request is queued separately at the user's direction. The existing photo viewer, thumbnail links, keyboard browsing and original images are retained for this release candidate.

## Phase log

### Phase 0 · Baseline

Python 3.12 ran all 16 unittest cases in 1.660 seconds with no failures or skips. Python compilation and JavaScript syntax checks passed. Chromium ran the two existing browser suites on isolated SQLite stores. The audit captured 24 public routes or redirects and 10 authenticated Studio views at 390 and 1440 px. `docs/audit/before-metrics.json` contains response, resource and rendering measurements. Guest `/profile` shows the sign-in destination. The baseline archive used commit `9a2055f`; application changes were not included in these captures.

### Phase 1 · Conversion

Added an account-free size guide with native navigation and optional dialog, mobile enquiry shortcuts, intentional unknown prices, owner-entered dispatch and measurements, and distinct unknown and zero inventory. A product-specific consent form records restock interest separately from newsletter subscriptions. It provides no delivery guarantee. The Studio inbox lists restock interest. Product routes, Instagram preparation, and protected website requests retain their roles. Eighteen server tests passed, including restock CSRF, email and consent validation, deduplication, and persistence of approved price, dispatch and stock fields.

### Phases 2–4 · Design, storefront and Studio

Centralized editorial tokens, removed skew from the campaign and product entrance, differentiated the lookbook with secondary original photos, aligned related items with shop cards, and improved filter discovery and mobile menu dismissal. The owner can search the media library by title, alt text and folder, see stored upload sizes and photo dimensions, and edit optional care, service and studio copy. Draft/publish protections and existing media storage remain in place. Eighteen unit tests and the isolated Chromium Studio scenario passed. A test locator was updated to match the new stock label and to distinguish the mobile shortcut from the account order link.

### Phase 5 · Asset and cache boundaries

Validated SHA-256 content versions receive immutable cache headers. Unversioned and incorrect versions stay revalidatable. Shared HTML caching is limited to the cookie-free catalogue homepage. Two isolated sessions verified that saved counts stay private. Retained local font delivery and supplied the upstream font notices. All eighteen server tests passed.

### Phase 6 · Search visibility

Separated canonical origin from approval to index. The demonstration still uses noindex. A production-equivalent local test verified collection pages, private exclusions, the sitemap, multi-image Product JSON-LD, and offers only for configured prices with a supported availability mapping. The published sitemap uses real collection and policy URLs. Unit tests passed. Live indexing was outside this pass.

### Phase 7 · Responsive and accessibility checks

Chromium checked 11 public views across 320, 360, 390, 430, 768, 1024, 1280, 1440 and 1920 px for horizontal overflow. All 99 checks passed. Axe reported two serious target-size findings in the initial campaign, both on the Studio media disclosure. After increasing the control size, axe reported zero violations across 22 public and 10 Studio views at 390 and 1440 px. Chromium interaction checks covered mobile menu dismissal, size-guide keyboard focus and Escape, reduced motion and native photo links. With JavaScript disabled, search filters, lookbook, photo links, size guidance and Instagram message preparation remained accessible. This evidence does not establish full WCAG conformance.

### Phase 8 · Security and database verification

All 18 Python unit tests passed in 2.086 seconds on Python 3.12. Python compilation, JavaScript syntax and Git whitespace checks passed. Both existing Playwright Chromium suites passed, including customer journeys, role restrictions, draft privacy, product and media publishing, and enquiry updates. The loopback PostgreSQL test upgraded an existing synthetic database, preserved its prior enquiry count, rejected unauthenticated Studio access, and deduplicated product restock interest. The SQLite suites independently exercised CSRF, order states, uploads, session isolation and cache restrictions.

Firefox failed at launch with a browser profile error. WebKit and physical Android and iOS devices were unavailable. The live GET-only checks are evidence of route availability only. No live forms or messages were submitted. Local media persistence does not verify permissions or durability on the intended production storage and database.

### Phase 9 · Visual and lab review

Matched 390 and 1440 px captures are in `docs/audit/`. The comparison sheets show homepage, collection and product. The first mobile collection pass captured a layout shift of 0.200 when JavaScript closed the initially open filters. Search now starts as a native server-rendered disclosure unless a search or filter is active. The final repeated measurement was 0.002 in direct Chromium and 0.001 in Lighthouse.

| Page | Mobile Lighthouse performance | Mobile Lighthouse LCP | Direct mobile transfer | Direct image transfer | Direct requests |
| --- | --- | --- | --- | --- | --- |
| Home | 95 → 83 | 2.80 s → 2.89 s | 332 → 375 kB | 186 → 226 kB | 15 → 17 |
| Shop | 98 → 99 | 2.26 s → 2.19 s | 225 → 227 kB | 117 → 117 kB | 11 → 12 |
| Vellai Pura | 95 → 93 | 2.93 s → 3.08 s | 573 → 522 kB | 456 → 398 kB | 16 → 16 |

Desktop performance scored 100 on all three before and after. Mobile and desktop accessibility and best-practices scores were 100 on the audited pages. Demo SEO was 66 with deliberate noindex. Vellai Pura scored 100 in the separate, index-enabled, synthetic production-equivalent SEO check. Lighthouse measured about 701 kB on the mobile product page. Its request window and device profile differ from the 522 kB direct 390 px capture. Captured homepage and Vellai Pura LCP exceeded the 2.5 s target. Homepage also missed Performance 90. Render-blocking CSS and rendering delay remain optimization opportunities.

`docs/audit/lighthouse.json` records throttling, transfer, request counts, CLS, local server response, and TBT per run. `docs/audit/before-metrics.json` and `docs/audit/after-metrics.json` record per-page browser bytes for images, fonts, JavaScript and CSS, navigation timing and errors. The final 24 direct public viewport captures reported no console errors or failed requests. These are lab measurements using isolated SQLite and Waitress on loopback. The Lighthouse mobile simulation used 150 ms RTT, approximately 1.6 Mbps download and 4× CPU slowdown. Desktop used the Lighthouse desktop preset. Field INP and live customer performance were unavailable.

### Phase 10 · Handover and packaging

`docs/OWNER-HANDOVER.md` explains the product, media, draft and publishing workflow and separates newsletter consent from per-piece restock interest. `docs/DEPLOYMENT.md` describes the deployment environments, cache limits, database migration, persistent media, and rollback decisions. The build packages application source, public media, tests and handover documents. Synthetic audit files travel in a separate evidence archive. Archive integrity, entry names, recognized credential patterns, and catalogue and SQLite smoke tests were verified against the extracted source.

**Verdict: CONDITIONAL GO — DEMONSTRATION WITH LIMITATIONS.** The storefront and owner workflows can be demonstrated with isolated data. A commercial launch still requires approved brand information and hosting, production persistence and recovery checks, and broader browser and real-device validation. Production data, credentials and deployment were outside this implementation. No payments, domains or paid infrastructure were activated.

## Local Git record

| Phase | Commit | Subject |
| --- | --- | --- |
| 0 | `b96db63` | Record AYAVI architecture and local baseline evidence |
| 1 | `4b7370e` | Add product guidance and consented restock interest |
| 2 | `63d850d` | Define AYAVI editorial design tokens and principles |
| 3 | `f3dccf4` | Refine campaign, editorial pages and catalogue discovery |
| 4 | `03b9540` | Improve owner content and media administration |
| 5 | `b3a44a9` | Enforce fingerprinted caching and private HTML isolation |
| 6 | `b0fb7f4` | Gate search indexing and publish accurate structured data |
| 7 | `ac13c97` | Verify responsive layouts, accessibility and native fallbacks |
| 8 | `f3b73c0` | Record security regression and PostgreSQL upgrade verification |
| 9 | `d7bea6e` | Stabilize collection layout and record visual and lab evidence |
| 10 | Packaging commit | Build and document the local commercial handover |

## Campaign and commerce refinement

**Candidate scope.** This pass starts from `49b2f5b`, the committed swipe-gallery build. It refines the full storefront design, verifies the retained product gallery, and adds owner-managed fabric and enquiry sections, responsive media renditions and separate subscription operations. The photographic campaign and textile chapters use AYAVI's original assets. Prices, stock, policies, payments and order-state rules did not change.

**Reference review.** Apple informed the hierarchy of one image, one proposition and one action. Nike and Zara's public navigation informed fast access to search, categories and collections. Fear of God’s editorial separation informed the featured edit. Raw Mango’s named crafts and Nicobar’s separation of editorial and service informed fabric chapters and the enquiry close. COS’s location gateway was accessible, while its regional editorial page and the requested Sabyasachi collection endpoint could not be fully inspected through the reference tool. [Apple](https://www.apple.com/) · [Nike](https://www.nike.com/) · [Zara India](https://www.zara.com/in/) · [Fear of God](https://fearofgod.com/) · [COS](https://www.cos.com/) · [Raw Mango](https://rawmango.com/pages/raw-mango) · [Nicobar](https://www.nicobar.com/) · [Sabyasachi](https://www.sabyasachi.com/)

**Refinement passes.** Initial captures showed the small mounted opening and repetitive product presentation. The first pass replaced both with an unframed split campaign, distinct featured and fabric sections, and a disciplined card system. Mobile and desktop inspection led to a taller mobile image field, simpler chapter links and a three-card composition with a single wide lead. Browser and reviewer findings then led to a scrollable sticky menu, separate built-in and explicit collection filter state, clear fabric names, bounded media queries and graceful malformed-form errors. Lighthouse exposed avoidable alternate-photo downloads. The final shop defers alternate photography until the customer hovers or swipes. [Before and after captures](docs/audit/campaign/)

### Commercial rubric

These are review judgments on a 10-point scale. They are not derived mechanically from tool scores. The baseline and revised candidate were inspected at matching widths. Each remaining gap explains why the revised score is below the requested standard.

| Area | Before | Revised | Evidence, refinement and remaining limitation |
| --- | ---: | ---: | --- |
| Brand identity | 8.0 | 9.0 | Retained the elephant mark, two typefaces, textiles and colors. The campaign now uses a distinct AYAVI photograph and a dedicated fabric story. An owner-approved campaign library is still small. |
| Visual sophistication | 7.5 | 8.8 | Removed the stage backing and repeated grid. Added an editorial triptych and art-directed textile pairings. The range of wide originals still limits composition. |
| Typography | 8.0 | 8.8 | Restored a clear display, text and caption scale across shopping and campaign. Studio copy and unusually long names need broader owner-supplied content testing. |
| Colour system | 8.5 | 9.0 | Evergreen, paper and marigold have defined roles in navigation, content and action. Automated contrast checks do not replace a full manual review. |
| Layout and spacing | 7.8 | 8.8 | A wide lead plus two smaller cards resolves the mobile orphan. Some detail and policy screens still use the established legacy layout. |
| Product photography | 8.3 | 9.0 | Photographer originals, native proportions, responsive variants and real crops. Legacy uploads still need replacement or an approved batch regeneration to obtain new renditions. |
| Homepage | 7.3 | 9.0 | One CTA, manual campaign transitions, three fabric chapters and an enquiry close. The story remains limited to the owner’s approved information. |
| Shopping | 7.7 | 9.0 | Immediate fabric chips, live counts, native filters and browser history. A larger real collection still needs usability review. |
| Product pages | 8.5 | 9.0 | Existing purchase information and zoom were verified. Desktop pins the gallery beside the product story. The right-hand detail column continues to scroll, and approved measurements and actual prices are missing. |
| Gallery interactions | 9.0 | 9.1 | Native swipe, mouse drag, wheel, thumbnail selection and synchronized zoom passed in Chromium. Real iOS hardware and WebKit are unverified. |
| Motion | 7.8 | 8.6 | Removed tilted stage chrome. Added manual photographic settling, dark/light editorial sections and native view-timeline effects. Shared-element handoffs and representative hardware frame rates were not verified. |
| Mobile | 8.2 | 8.9 | Seven-width sweep, restrained menu, touch cards and fixed enquiry access. Physical phones and tablets remain unverified. |
| Navigation | 7.8 | 8.8 | Sticky header, explicit current state, scrollable short-screen menu and grouped footer. A large customized Studio menu needs real owner testing. |
| Conversion | 7.0 | 8.0 | Verified guest copy-and-open Instagram enquiry, restock and customer account flows. Inventory, policies and merchant response time constrain launch. |
| Accessibility | 8.4 | 9.0 | Product and primary public views checked with axe, keyboard and reduced motion. Screen-reader and physical device audits remain outstanding. |
| Performance | 8.2 | 8.8 | Responsive uploads, viewport preload, deferred alternate photography, and validated immutable static assets. See the measured LCP and browser caveats below. |
| SEO | 8.2 | 9.1 | Canonical metadata, BreadcrumbList, genuine Product data and explicit indexing remained in place. A local production-equivalent indexable audit does not verify the deployed crawl. |
| Backend | 8.4 | 9.0 | SQLite and isolated PostgreSQL exercised publishing, enquiries, image privacy and new subscription operations. Production durability and recovery have not been rehearsed. |
| CMS usability | 7.9 | 8.7 | Published storefront controls, responsive upload handling and separate audience management now work in Studio. No moderated owner usability session has run. |
| Security | 8.5 | 9.0 | Regression coverage for CSRF, roles, private drafts/media, session-bound data and verified fingerprints. Production MFA and recovery are still operational gaps. |
| Maintainability | 8.1 | 8.7 | Shared photo template, bounded queries and existing Flask architecture. Core CSS still serves public and Studio surfaces together. |
| Commercial readiness | 7.0 | 8.1 | Local workflows can be demonstrated. A public commercial launch needs approved business data, hosting, recovery and device checks. |

### Release decisions and content needed

The owner must confirm actual prices, availability, size charts and garment measurements, care, final shipping and returns terms, an approved contact and fulfilment workflow, and the photography choices for future campaigns. Confirm commercial hosting, production indexing approval, deployment ownership, backup and restore, and admin MFA and recovery. Newsletter and restock automation require a configured and approved provider. Payments remain disabled.

### Verified measurements

| Mobile Lighthouse | Performance before → after | LCP before → after | Transfer before → after | Candidate CLS |
| --- | --- | --- | --- | --- |
| Homepage | 93 → 95 | 3.02 s → 2.86 s | 502 → 449 kB | 0.00096 |
| Shop | 97 → 97 | 2.41 s → 2.34 s | 236 → 244 kB | 0.00077 |
| Vellai Pura | 85 → 91 | 3.11 s → 3.24 s | 502 → 529 kB | 0.00021 |

All three achieved 100 for accessibility and best practices. The production-equivalent local candidate achieved 100 for SEO. The baseline SEO score was 66 under its intentional demo noindex configuration. The product page met the 700 kB transfer budget and all pages met the 0.1 CLS threshold. The homepage and product missed 2.5 s LCP, and the product missed the desired 95 performance score. Lighthouse flagged render-blocking shared CSS on those pages. The product loads its first responsive textile image at high priority and retains image quality. These lab timings vary across runs and do not measure field INP or frame cadence. [Mobile Lighthouse measurements](docs/audit/campaign/lighthouse-mobile.json)

Verification also included 22 Python tests, Python compilation, JavaScript syntax checks, catalogue-only smoke checks, and the Chromium storefront, campaign, product gallery and Studio suites. The campaign run checked 11 routes at 320, 390, 430, 768, 1024, 1440 and 1920 px. Axe found zero reported violations in the audited public, gallery and storefront regression views. The isolated PostgreSQL test upgraded the prior schema and verified upload, protected derivatives, publish, unpublish and subscription removal. Firefox, WebKit and physical devices were unavailable in this environment. The results cover the tested workflows and configurations. They do not establish full WCAG conformance or exhaustive cross-device verification.

**CONDITIONAL GO — private client demonstration.** The average rubric score is 8.8/10, up from 8.0/10. The owner can demonstrate the store with synthetic data. Commercial release remains conditional on approved stock, prices, fit and policies, production persistence and account recovery checks, and independent real-device and accessibility review.

## Cinematic homepage and AYAVI branding

The homepage browser and share title now default to “AYAVI”. The exact former “AYAVI | Made-to-order clothing” title is normalized for existing Studio records. Custom titles and the made-to-order enquiry content retain their existing behavior. The header and footer render the original elephant mark larger, with tighter framing and more contrast on the built-in artwork. Custom Studio logos use their original proportions.

The previous hero changed photographs only when visitors used an arrow, and hid the current frame before a 280 ms fade. The new showcase starts every five seconds when the page and hero are visible. It prepares only the next image, waits for decoding, then places it over the old photograph for a 1,100 ms crossfade. The previous frame remains underneath until the transition completes. The hero has a single discreet pause/play control. Reduced-motion visitors and browsers with scripting disabled see the lead image at rest.

Studio can set a lead photograph and ordered follow-up photographs with the existing draft and publish flow. If the owner leaves the campaign media fields blank, the homepage uses one portrait per featured published design. A narrow pointer-only shop hover briefly waits before loading and fading to the alternate photograph. The explicit desktop toggle and mobile swipe remain available. The card and copy stay still, and the photo hover duration is 500 ms. No animation dependency was added.

Baseline captures came from the previously deployed release. Candidate captures use the local application with an isolated SQLite catalogue. [Before and after screenshots](docs/audit/cinematic/)

| Mobile Lighthouse 12.8.2 | Previous baseline | Cinematic candidate |
| --- | ---: | ---: |
| Performance | 95 | 95 |
| Accessibility | 100 | 100 |
| LCP | 2.86 s | 2.78 s |
| CLS | 0.0010 | 0.0008 |
| Initial transfer | 449 kB | 457 kB |

Results use Chromium and local Waitress with Lighthouse’s simulated mobile 150 ms RTT, 1.6 Mbps throughput and 4× CPU slowdown. Homepage LCP is still above the 2.5 s target. The previous baseline is an earlier lab run, and small changes can fall within run-to-run variation. [Measured results](docs/audit/cinematic/lighthouse-mobile.json)

All 22 unit tests, Python compilation, JavaScript syntax, Chromium campaign, storefront, gallery and Studio suites passed. The dedicated showcase check passed two complete cycles with a delayed image, verified overlapping decoded frames and stable headline geometry, and checked manual pause, simulated tab visibility and the no-script fallback. Studio tests verify campaign order and media privacy before publication. Physical-device frame cadence, Safari and owner-set per-photo focal points remain outside the verified scope. This release is prepared locally.

## Campaign photography and captions

The new photograph captions use AYAVI's Instrument Serif over a small shaded area near the play control. Each caption belongs to its photograph and follows the dissolve. Two rendered passes led to tighter shading and a desktop Vellai Pura crop that preserves more of the dupatta. The opening establishes the silhouette, the middle image shows the red Tussar drape, and the last returns to a portrait. The existing product galleries retain their own controls.

Studio can choose per-photo framing for desktop and mobile and enter an optional caption. These controls use the existing draft and publication flow with no schema migration. Published settings are applied in the stored photo order. Legacy rows keep automatic framing and use the linked product name when AYAVI can identify it. Unknown uploaded photographs rely on their existing alt text until the owner adds a caption. Focal-point presets are allowlisted and captions are escaped in Jinja. No extra scripts, style exceptions or network dependencies are needed.

Rendered campaign screenshots cover 390, 768, 1024, 1440 and 1920 px. Representative shop, product, About and Support views were reviewed alongside each campaign photograph. The browser recordings cover two full cycles at phone and desktop widths. Local browser emulation does not measure frame cadence on physical devices. [Photography review captures](docs/audit/photography/)

All 22 Python tests, compilation and JavaScript syntax checks passed. The Chromium storefront, campaign, product-gallery, showcase and Studio suites passed. Axe reported zero violations in their audited views. Studio browser coverage includes editing a caption and focal point, verifying the mobile crop in private preview, and publishing the caption. A 390 px touch viewport completed a campaign loop with 150 ms simulated latency, 1.6 Mbps download and 4× CPU slowdown. The public homepage returned HTTP 200 and still served the previous title without these captions. This update was prepared locally.
