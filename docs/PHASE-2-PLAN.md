# AYAVI Phase 2 implementation

- Keep the Flask application, customer records, password and session handling, and private database volume. Migrate source catalog records and original images into the CMS without discarding existing content.
- Give products independent draft and live revisions, with normalized stock variants, collection assignments and ordered media. Give the homepage, navigation and store settings their own committed draft and live versions.
- Build an owner-focused studio at `/admin` with product editing, media management, inventory, collections, settings, previews and an enquiry queue.
- Switch product purchase entry points to Instagram enquiry. Validate the published variant server-side, preserve provenance and distinguish a prepared enquiry from a delivered message. Keep online and hybrid payment plans inactive.
- Verify upgrades against isolated SQLite data and realistic browser interactions. Back up the private preview database before upgrading it. Prepare Vercel configuration without provisioning public services.
