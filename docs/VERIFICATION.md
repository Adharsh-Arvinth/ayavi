# AYAVI verification and performance

## Scope and results

The Cloud preview runs the Flask application with its durable workspace database. Browser and automated write tests ran against separate synthetic databases, including the production-configured localhost test origin. The production-style test origin used an example canonical domain to verify indexing behavior. It was never deployed.

- Python integration suite: nine tests covering catalog search/filter results, canonical URLs and sitemap, quantity validation and removal, guest wishlist and account persistence, request deduplication and tracking confidentiality, saved delivery details and account isolation, consent and support, studio status and image uploads, CSRF and restricted paths.
- Browser suite: Chromium at 320×720, 390×844, 768×1024, 1024×768 and 1440×1050. It verifies link targets and asset responses, no horizontal overflow, navigation, search, saving a product, touch/keyboard image controls, request bag updates, guest submission and private tracking. The lookbook also renders with JavaScript disabled. A separate live-preview check exercised all three automatic campaign slides, the 3D product entrance, and alternate-photo hover.
- Firefox: the installed Playwright browser timed out at launch because its sandbox and software compositor could not initialize in this workspace. No Firefox or Safari compatibility result is claimed.
- Accessibility: zero automated axe violations were reported in the covered scans. Axe WCAG 2/2.1 A and AA checks on the homepage, collection, product page, legacy order page, client services and sign-in. Automated scans complement keyboard, touch and reduced-motion checks. They do not certify full conformance.
- Build: Python byte-compilation, JavaScript syntax checks, Ruff and Pyright ran locally. The project builds an audited source archive and validates the Vercel rewrite config with a sample HTTPS origin. Docker build and Vercel deployment were not run in this workspace.
- Payments: no provider was connected. No payment sandbox, collection of funds, or courier integration was exercised.

## Lighthouse 12.8.2 homepage lab runs

| Metric | Mobile | Desktop | Target |
| --- | ---: | ---: | --- |
| Performance | 94 | 100 | ≥90 |
| Accessibility | 100 | 100 | ≥95 |
| Best Practices | 100 | 100 | ≥95 |
| SEO | 100 | 100 | ≥95 |
| LCP | 3.0 s | 0.6 s | ≤2.5 s |
| CLS | 0.004 | 0 | ≤0.1 |
| Total Blocking Time | 0 ms | 0 ms | Lab indicator only |

The mobile LCP goal remains unmet. The production-configured localhost runs are controlled lab measurements, not field performance. INP requires representative user interaction data and was not measured. The live private Cloud preview deliberately sends noindex and its crawl policy differs from the production configuration. No production domain was audited.

Original photography is kept at full resolution in the image viewer. Collection and hero paths use WebP derivatives, responsive source sizing, and an AVIF hero with WebP fallback. The first photo is preloaded; gallery photos and alternate angles load lazily. The mobile opening shows the first photo immediately, and layered perspective is available without a WebGL bundle.

## Reproduce the browser checks

Install Playwright and optionally `@axe-core/playwright` in a separate QA environment. Start the app with an isolated `AYAVI_DATA` directory. The browser suite submits synthetic requests.

```sh
AYAVI_TEST_ORIGIN=http://127.0.0.1:3010 \
AYAVI_CHROMIUM=/usr/bin/chromium \
AYAVI_SCREENSHOTS=./dist/review \
node tests/browser.cjs
```

Set `AYAVI_PLAYWRIGHT` and `AYAVI_AXE` to absolute module paths if your packages are installed outside this repository. If using Playwright’s bundled Chromium, omit `AYAVI_CHROMIUM`.
