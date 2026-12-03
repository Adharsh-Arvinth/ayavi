# Running AYAVI Studio

## Set up the owner account

Configure the deployment with its own private PostgreSQL connection and signing secret. Retrieve the one-time setup code from the deployment environment, open `/studio-admin/setup`, and choose the owner's email and a unique password. Remove the setup variable after registration and redeploy. Use `/studio-admin/sign-in` afterward. Store credentials and recovery information in the owner's password manager.

Keep production and preview logins, signing secrets, and databases separate. Transfer access to the owner through GitHub, the hosting provider, and the database provider. Review who still needs access after handover.

## Add or update a design

1. In **Media library**, upload the approved product photographs. Add accurate alt text and a useful folder name. The Vercel build allows 3 MB per file and 4 MB per submission. Make several uploads for a larger shoot.
2. In **Products**, add a product or open its draft. Enter the approved name, slug, fabric, care, price, availability, and distinct SKU for each size and colour. Leave price empty until approved. Leave variant stock empty if it is unknown and enter zero when a variant is out of stock. Record current stock before setting **Available**. Enter dispatch times and garment measurements only when verified.
3. In **Collections**, create or edit collection names and their visibility. Assign products from the product editor.
4. Set the primary photograph and order the gallery. Save the draft and use **Preview draft** to review it. Publish only after checking photos, price, availability, and variants. Use **Unpublish** or **Archive** when a design should leave the storefront.

## Change the storefront

Use **Homepage** for the campaign, story, and featured designs. Use **Navigation** for menu links and **Store and SEO** for the logo, contact details, shipping, returns, privacy, metadata, and Instagram destination. Save changes as drafts, open the preview, then publish. The owner can close all enquiries or turn off restock enquiries for sold-out pieces.

Use the product measurements and the public size guide to help customers distinguish garment measurements from body measurements. Use Studio content fields for approved care, fit and frequently asked questions.

## Handle enquiries and orders

The **Instagram enquiries** inbox records messages prepared on the website when the database is enabled. Search by product, SKU, or reference. Filter by status. Use internal notes to record fulfilment details and update **Contacted**, **Converted**, or **Closed** only after confirming what happened with the customer. The inbox shows up to 200 matching records. CSV export includes up to 5,000 matching records and can contain private notes. Keep it inside the business.

The customer copies the message and sends it on Instagram. The catalogue-only build prepares messages and shows the approved contact links. Website order requests that customers choose to submit through their accounts appear under **Orders**.

The **Restock interest** section shows contacts who consented to updates about a specific piece. These emails are stored separately from the newsletter list. Studio records interest for manual follow-up. Automated restock emails require a separate delivery integration.

## Before taking customer orders commercially

Supply final product names, descriptions, photo and video rights, fabric and care details, prices and tax treatment, actual inventory, made-to-order terms and lead times, sizes and measurements, shipping charges and territories, return and exchange terms, legal business details, contact channels, brand story, privacy disclosures and retention rules, and the approved owner account and support contacts.

Confirm a commercial hosting plan, backup schedule and restore procedure. Configure and test owner MFA, account recovery, email verification, and operational alerts before relying on them. Keep card payments in provider test mode during future integration. Commercial approval, live payments, domain purchase, DNS changes, and transfer of ownership are separate actions.
