# AYAVI security assessment

## Verified controls

- Public registration assigns the customer role server-side. Dashboard, uploads and status changes require an active admin session.
- Passwords use Werkzeug scrypt. Sessions use HttpOnly, Secure and SameSite Lax cookies over HTTPS. Account sessions have signed, high-entropy identifiers backed by expiring server-side records. Logout revokes the server record. Password changes revoke existing sessions.
- Form writes require same-session CSRF tokens. SQLite queries use bound parameters and Jinja autoescapes user data. Product image datasets use JSON encoding and attribute escaping.
- The request nonce has a database uniqueness constraint. Concurrent retries cannot create duplicate requests. The guest tracking form requires a private high-entropy code. The lookup response excludes shopper identity and delivery details.
- Image uploads require studio access and validated JPEG, PNG or WebP. Uploaded bytes are decoded under size and pixel limits, re-encoded to WebP, and exposed through generated image IDs.
- Security headers restrict scripts and object embedding, block MIME sniffing and cross-origin framing, and prevent client caching of personalized form and account responses. Private preview content is excluded from indexing.
- Rate limits apply to authentication, signup, checkout, tracking, support and photo uploads. A public deployment must define reliable client IP forwarding or enforce per-client limits at the trusted edge.
- Product-specific restock interest requires the existing CSRF session, explicit per-piece consent, a valid email, and a published sold-out design accepting enquiries. Email and product form a unique database key. Restock contact data is separate from the marketing list and is visible in the authorized Studio inbox.
- Public asset responses use a verified content version for immutable caching. Personalized catalogue, account, bag and Studio HTML retain private cache rules. A catalogue-only homepage may be shared for a short period when there is no request cookie or response session change.
- Publication and migration work was exercised against a loopback PostgreSQL fixture. Production customer data was outside the test scope.

## Release gaps

Before using the site with real customer data, configure HTTPS, protected backups and restore monitoring, transactional email and verified-email/account recovery, admin MFA, operational alerts, data retention and deletion procedures, and merchant-approved privacy and returns disclosures. Use independent secrets and databases for preview and production. Run an independent security review after configuring those services.

This review covered the existing application and checks in `tests/test_store.py`. Payment, courier, email delivery, infrastructure failover and third-party webhook behavior require configured providers and were outside the executable checks.
