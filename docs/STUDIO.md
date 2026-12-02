# AYAVI Studio handover

## Owner access

Open `/admin`. Guests are redirected to the studio sign-in. After signing in with the administrator account, the owner sees the studio sidebar. Public sign-up only creates customer accounts.

For a fresh store, use the one-time `admin-setup-code.txt` from the host's private `AYAVI_DATA` directory at `/studio-admin/setup`. Choose an owner email and a unique password of at least 12 characters. The setup page closes after the first administrator is created. A pre-existing administrator can sign in with the same account. Never put the code or the private directory in Git, Vercel assets, or a public link.

## Edit and publish a product

1. In **Media library**, upload photos or an MP4 and give them a folder and meaningful image description. Images are optimized to WebP. Files are stored in the persistent database. The 8 MB per-file limit and 10 MB request limit apply.
2. In **Products**, choose **Add a product** or open an existing design. Set its name, price, optional sale price, product information, visibility flags, collections and variant rows. A SKU identifies a size and colour. A product marked Available must have some positive stock before publishing.
3. Add files to **Product media** from the library. Use **First**, up and down to arrange them. The first image is the product cover. Save the draft.
4. Select **Preview draft** to check the product privately, then **Publish saved draft**. Draft edits stay separate from live data until publishing. Publishing never recreates the product's URL.
5. Use **Unpublish** to hide the product while preserving the draft. **Archive product** requires confirmation and keeps historical requests. Archived items can be restored as drafts. **Duplicate** makes a private copy and unique variant SKUs.

Use **Inventory** to review draft stock and edit variant rows. The CSV export includes draft prices and variant inventory. Bulk actions and CSV import are not part of this release. **Collections** changes the visibility of named groupings immediately; editing which collections a product belongs to uses the product's draft and publish flow.

## Change the storefront

Use **Homepage** to set campaign or banner images, choose featured products or a collection, edit text and links, and change section visibility and order. Use **Navigation** to assign menu labels and destinations. **Store and SEO** controls the brand mark, favicon, contact details, Instagram destination, announcement, footer, About page, policies and search defaults.

Save each draft, then use **Preview saved draft** to view it with the same storefront layout. **Publish site changes** publishes the saved site, including homepage, menu and settings, in one transaction. It does not publish product drafts. Replacing a shared media file updates every placement using it immediately; to stage a replacement instead, upload it as a new file and publish the updated placement. Unused files may be deleted. Used files are protected.

## Instagram flow

**Enquire on Instagram** uses the selected published SKU, size, colour and quantity to prepare an editable-by-copy message. The customer copies it and opens the configured destination, with a separate profile fallback. An Instagram login, pasting and sending are handled by the customer.

A website reference and the garment selections are stored in **Instagram enquiries** when the message is prepared. The new record is not proof of delivery or a read receipt. The studio can manually mark Contacted, Converted or Closed. This flow does not collect the customer's name, account or contact details. Historical storefront requests remain available under **Existing orders**.

**Payment planning** saves the intended mode, provider, currency, test/live preference, enablement preference and checkout label. Instagram remains the active mode for the demo even when Online or Hybrid is selected in planning. No payment JavaScript or API path is connected. Currency changes alter displayed currency labels and should be accompanied by an explicit price review; the application does not convert amounts.

## Persistent storage and Vercel demo

The Flask server uses a persistent private SQLite volume for CMS revisions, collections, variants, inventory, media, settings, enquiry records and audit events. The Phase 2 schema migrates the original products, gallery photos and legacy uploaded media without replacing the account or request tables.

Use Vercel as the public-facing rewrite layer only when the demo is approved. Configure `AYAVI_ORIGIN` to a persistent HTTPS Flask origin and keep the canonical domain setting empty for an unindexed demonstration. Preview and production origins must use separate databases and signing keys. Do not use Vercel's temporary filesystem for media or SQLite. Follow [deployment instructions](DEPLOYMENT.md).

For future payments, provision the merchant account and server secrets separately, such as `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` and `RAZORPAY_WEBHOOK_SECRET`. These names are reserved guidance and have no effect in the demo. Implement server-side totals, stock reservations, signed webhook verification, idempotent status updates and refund handling before activating a gate. Obtain explicit approval before enabling live mode or changing domains.
