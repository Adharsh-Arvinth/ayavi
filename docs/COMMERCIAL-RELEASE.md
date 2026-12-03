# AYAVI commercial release assessment

**Verdict · CONDITIONAL GO for a local or approved private client demonstration.** The catalogue, Instagram enquiry journey, and owner workflow work in the tested environments. Commercial launch still requires approved brand information, a suitable hosting plan, and verified operations. The candidate is on the local `release/ayavi-commercial-review` branch. The existing production deployment was not changed during this release pass.

## Executive summary

The baseline at `3deacc1` already had original campaign photography, product galleries, a PostgreSQL option, and an owner-managed Studio. Its catalogue-only enquiry route returned 404. The database-backed product page placed Instagram behind a secondary control. These changes make Instagram visible on eligible product pages in both modes while preserving on-site order requests for signed-in customers. Studio can now find, annotate, and export prepared enquiries. The three original catalogue entries retain their recorded sold-out status.

## Implementation matrix

| Area | Before | Release candidate | Verification and limit |
| --- | --- | --- | --- |
| Customer conversion | Catalogue-only enquiries unavailable. Instagram behind an expandable control with storage enabled. | Primary size, colour, and quantity form, accurate current sale or list price when available, a product URL, copy instructions, configured DM destination and profile fallback. `piece.html`, `cms.py`, `instagram-enquiry.html`. | Tested with JavaScript disabled and with stored enquiries. A customer sends the message in Instagram. Delivery and conversation synchronization require an integration. |
| Availability and browsing | Search and basic filters. Stock did not gate Instagram quantities. | Adds enquiry and coming-soon states, owner control for restocks, stock validation for in-stock variants, availability and price filters, and a filter reset. The secondary account-based request path stays available where appropriate. `server.py`, `cms.py`, `shop.html`, `photo-viewer.js`, `admin-settings.html`. | Exact price boundaries, quantity validation, and owner restock settings tested. Up-to-date stock, complete product specifications, and size measurements require owner input. |
| Studio | Existing publishing and status management. | Search, status filters, private notes, and protected CSV. Product export now reads PostgreSQL row values correctly. `admin-cms.html`, `cms.py`, `server.py`. | Tested with an existing PostgreSQL database and synthetic owner. The list is bounded to 200, exports to 5,000. Audit entries record owner updates. |
| Presentation | Full portraits and 3D hover already existed. Auto-rotation lacked controls. | Previous, next, pause/play, and position indicator with reduced-motion support. Slide transitions use opacity and horizontal movement. The third mobile card is centred when it would be alone. `index.html`, `app.js`, `style.css`. | Five viewport widths and touch input emulation. Full photographic viewer remains available. |
| Delivery | Several gallery thumbnails used original-resolution images. Mutable CSS and JS used no-store. | Responsive WebP thumbnails, AVIF product covers with WebP fallback, asset-version hashes, and revalidatable static cache headers. `piece.html`, `server.py`, `scripts/build-thumbnails.py`, `assets/catalog`. | Original assets remain available for the viewer. Static files are still served by Flask in this candidate. |
| Payment and checkout | Request tracking and payment planning only. | Requests and the inactive payment plan remain available. `docs/DEPLOYMENT.md` outlines Razorpay, signed webhooks, and fulfilment dependencies. | Online payments and live inventory reservation are outside this release. |

## Visual comparison

The evidence archive contains desktop and mobile captures of the homepage, product, collection, order, support, Studio overview, and enquiry inbox. It also includes the catalogue-only message receipt and quick comparison sheets. Studio captures use a local synthetic owner. The original mobile and desktop frames are included alongside the cropped comparison sheets.

## Performance report

Measurements use Lighthouse 12.8.2 in Chromium against two Waitress servers on the same cloud workstation, one built from `3deacc1` and one from the release candidate. The mobile preset uses simulated throttling at 150 ms RTT, 1,638 Kbps throughput, and 4× CPU slowdown. Desktop uses Lighthouse's desktop preset. These are individual cold lab observations on local SQLite. Values do not represent Vercel or real-user performance. Total Blocking Time is reported as a lab responsiveness measure. Field INP was unavailable.

| Page | Performance | Accessibility | Best practices | SEO in demo | LCP | CLS | TBT | Transfer | Requests | Image transfer | JS transfer |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Home mobile | 96 → 96 | 100 → 100 | 100 → 100 | 66 → 66 | 2.72 → 2.71 s | 0 → 0 | 0 → 0 ms | 470 → 473 KB | 16 → 16 | 325 → 325 KB | 8.0 → 9.6 KB |
| Home desktop | 100 → 100 | 100 → 100 | 100 → 100 | 66 → 66 | 0.53 → 0.55 s | 0 → 0 | 0 → 0 ms | 405 → 408 KB | 16 → 16 | 260 → 259 KB | 8.0 → 9.6 KB |
| Product mobile | 94 → 96 | 100 → 100 | 100 → 100 | 66 → 66 | 3.02 → 2.71 s | 0 → 0 | 0 → 0 ms | 2,154 → 670 KB | 20 → 20 | 2,036 → 549 KB | 4.1 → 4.7 KB |

The mobile product page transferred 69% fewer bytes and met the approximate 700 KB budget. Mobile LCP on both measured pages remained above the 2.5 s target. KB values use decimal units and are rounded. Automated accessibility scores do not establish compliance.

Both versions use demo noindex settings in the lab. Confirm discoverability separately on an authorized production preview. Public production indexing settings were not changed. The measured cache behavior is no-store for account, Studio, and enquiry HTML. Static CSS and JavaScript have a one-hour freshness lifetime and an ETag, with no session cookie attached. CMS media keeps its existing validation and draft visibility rules.

## Test report

- Python suite · 16 passed, zero failed, zero skipped. Added regression coverage for catalogue-only preparation, private enquiry notes and exports, and restock controls. Extended existing tests for exact price filters and quantity above stock.
- Chromium storefront · five responsive sizes, server-rendered lookbook without JavaScript, and axe checks on six routes. The Studio browser scenario covered owner onboarding, sign-in, upload, draft access, publishing, enquiry generation, and notes and status persistence.
- PostgreSQL · started the old build against an isolated database, created a synthetic owner and an enquiry, then opened the database with the candidate. The account and reference survived the additive migration. Tested repeated notes updates, filtering, both CSV exports, and rejection of an anonymous export.
- Additional Chromium checks covered the no-JavaScript catalogue enquiry, manual mobile campaign controls with reduced motion, and successful AVIF decoding. Source archive creation, Python compilation, and JavaScript syntax checks ran locally. Firefox exited before the scenario ran because its browser profile could not initialize in the cloud workspace. Actual Instagram message delivery, Safari/iOS hardware, assistive technology, and production deployment build execution remain unverified.

## Security and privacy

The audit found that permanent sessions could refresh their cookies on public asset requests. The release disables cookie refresh on every request and verifies that public CSS carries neither a session cookie nor a `Vary: Cookie` key. Authenticated account and Studio responses retain no-store caching. CSV cells that could be interpreted as spreadsheet formulas are escaped. Enquiry searches use bound parameters and literal wildcard escaping. Notes, exports, and publish operations are owner-gated. New tests and existing suites exercised role isolation, CSRF, invalid media and quantity validation, and draft visibility.

Operational gates remain for a commercial launch. Approve a data retention and access policy, verify backups and a trial restore, configure admin MFA and account recovery, decide on email verification before broad account use, and establish error and quota alerts. The current work does not constitute a penetration test or an accessibility compliance certification.

## Deployment and owner handover

Use [Deployment](DEPLOYMENT.md) for local startup, environment variables, PostgreSQL permissions and managed upload storage. Run `python scripts/build.py` after the current tests pass. `vercel.json` identifies the Flask entry point and Mumbai runtime. The Flask app supports a catalogue-only preview with no database URL, or private writes through a restricted PostgreSQL schema. Use separate preview secrets and schema. The migration creates the notes table and index when the database-enabled app first serves a qualifying request. It preserves previous enquiry records.

For a future approved Vercel release, record the current deployment ID, take a protected database backup, deploy a protected preview against an isolated schema, verify signup, enquiries, and Studio, then deploy the approved revision. To roll back the app, restore the prior known-good Vercel deployment. The additive notes migration can remain in place during an application rollback. Use the database backup and a rehearsed restore only if data recovery is required.

Vercel permits commercial use on Pro or Enterprise under its fair-use terms. The connected team's response did not expose its billing plan. Confirm eligibility with the owner before using it commercially. The Vercel request size and Supabase storage limits still apply. No domain, hosting subscription, live payment, DNS change, or production deployment was authorized or started for this candidate. [Vercel Fair Use Guidelines](https://vercel.com/docs/limits/fair-use-guidelines)

The [owner handover](OWNER-HANDOVER.md) covers account setup, catalogue and media ownership, publishing, enquiries, and a checklist of inputs still needed from AYAVI.
