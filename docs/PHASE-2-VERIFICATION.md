# Phase 2 verification

## Checks run

- Thirteen Python integration tests ran against disposable SQLite databases. They covered the Phase 1 regression suite and the Phase 2 administrator, publishing, media, settings and enquiry cases.
- The admin tests exercised single-use onboarding, owner sign-in, customer and guest access denial, CSRF, image validation and replacement, media metadata, deletion confirmation, draft-only media, product creation and editing, price and stock changes, collection assignment, product duplication, publish, unpublish, archive, restore, CSV export, private preview, banner upload, branding, navigation, Instagram destination and saved payment plans.
- The enquiry tests verified published SKUs, variant and quantity validation, an Instagram profile fallback, replay deduplication and manual enquiry status changes. No Instagram message was sent.
- A real, synthetic MP4 uploaded on an isolated backend and served as `video/mp4` with HTTP byte-range support. Anonymous access to the unpublished file returned 404.
- Chromium checked the storefront at 320, 390, 768, 1024 and 1440 px. The full mobile owner flow at 390 px covered setup, separate login, photo upload, product creation, preview, publish, guest message preparation, clipboard behavior, status changes after reload, and ten admin pages. Independent browser contexts checked public and draft isolation.
- Automated axe scans found zero WCAG A/AA violations on six sampled storefront pages. This does not certify all pages or guided tasks. No Firefox or Safari result is claimed for Phase 2.
- The existing private database was backed up before installing the update. The additive migration passed first on a copy and the three existing products stayed available afterward.
- Static JavaScript and Python compilation, Ruff, Pyright, archive integrity and the Vercel external-origin configuration were checked locally.

## Security and operational boundaries

Server-side admin roles protect the CMS, previews, media writes, inventory and status changes. Admin writes require the existing CSRF/session checks and produce audit events. Draft product images are accessible to studio users, and public access to new uploaded files is granted through live product or site references. Supplied text is escaped. Form links are restricted to local paths and HTTPS, with Instagram destinations restricted to that account's profile or direct-message URL.

Phase 2 uses application authorization and a private SQLite volume. There is no public database endpoint or Supabase integration. The demo stores no Instagram customer identity. No payment API or delivery acknowledgement is simulated. Production operation still needs a persistent HTTPS origin, deployment credentials, merchant approval and a secure production integration review. See [Studio handover](STUDIO.md) and [Deployment](DEPLOYMENT.md).
