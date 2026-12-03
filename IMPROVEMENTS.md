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
