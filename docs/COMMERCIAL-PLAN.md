# AYAVI commercial release plan

**Goal**. Prepare a locally verified client demonstration with Instagram as the primary enquiry channel.

**Architecture**. Extend the existing Flask and Jinja storefront and Studio. Preserve read-only catalogue operation without a managed database and retain separately scoped write access with PostgreSQL.

1. Reproduce the current enquiry gap and record visual, browser and Lighthouse baselines.
2. Enable account-free enquiries in both modes. Verify accurate price and variant handling, duplicate prevention and wording that distinguishes preparation from sending.
3. Extend private enquiry management with filtering, internal notes, an audit history and CSV export. Verify migration against an existing database and check customer permissions.
4. Refine the catalogue, campaign controls and photo delivery. Verify full-garment framing, reduced motion, responsive layouts, cache boundaries and search/filter URLs.
5. Run release tests and package evidence, deployment instructions and the owner handover. Keep the release branch local pending production approval.
