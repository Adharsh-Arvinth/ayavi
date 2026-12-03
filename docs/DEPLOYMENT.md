# Running and releasing AYAVI

For Phase 2 content management and Instagram enquiry setup, see [Studio handover](STUDIO.md).
For the commercial candidate, see the [release assessment](COMMERCIAL-RELEASE.md) and [owner guide](OWNER-HANDOVER.md).
## Local development

Use Python 3.12. Install the pinned dependencies in a virtual environment.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p instance
chmod 700 instance
AYAVI_DATA="$PWD/instance" AYAVI_LOCAL_HTTP=1 python server.py
```

Open `http://localhost:3000/` for a loopback development server. Use a separate `AYAVI_DATA` for QA. The server uses Waitress and initializes tables without deleting existing SQLite records. `AYAVI_LOCAL_HTTP=1` is for trusted local development only. Use HTTPS and secure cookies everywhere else.

The first launch writes `admin-setup-code.txt` inside the private data directory. Read it from the host with operator access and enter it at `/studio-admin/setup`. The code is removed after one admin is created. Use `/studio-admin/sign-in` after setup.

## Environment variables

| Variable | Runtime | Purpose |
| --- | --- | --- |
| `AYAVI_DATA` | Flask | Absolute path to a private persistent directory. Holds SQLite, uploaded images in the database, and local setup secrets. |
| `AYAVI_SECRET_KEY` | Flask | Strong per-environment signing secret. Leave unset only for environments that can persist the generated private key file. Rotating it invalidates outstanding sessions and any in-progress checkout form. |
| `AYAVI_PUBLIC_URL` | Flask | Approved canonical HTTPS origin. Keep empty for private staging. Setting it enables public catalog SEO routes. |
| `AYAVI_PORT` | Flask | Listen port, default 3000. |
| `AYAVI_LOCAL_HTTP` | Flask | Set to 1 for local HTTP only. Omit in HTTPS. |
| `AYAVI_DATABASE_URL` | Flask / Vercel | Server-only PostgreSQL URL for the writable store. Configure verified TLS and a login restricted to the store schema. |
| `AYAVI_ADMIN_SETUP_CODE` | Flask / Vercel | Optional random secret of at least 32 characters. It enables the one-time owner signup for a new Postgres installation. Remove it after the owner account is created. |

## Release verification

```sh
python -m unittest discover -s tests -v
python -m compileall -q server.py catalog.py scripts tests
for file in *.js scripts/*.mjs tests/*.cjs; do node --check "$file" || exit 1; done
python scripts/build.py
```

The last command produces `dist/AYAVI-storefront.zip` without database files, environment secrets, cached dependencies, old archives, or the Git directory. CI runs source and server checks for pull requests. The browser suite uses an isolated origin and submits synthetic requests to it. See `docs/VERIFICATION.md`.

Run `python scripts/build-thumbnails.py` when the source catalogue's original images change. The command regenerates the checked-in WebP previews and responsive AVIF covers. Keep the full originals for the gallery viewer.

## GitHub and Vercel

Vercel runs `app.py`. Without `AYAVI_DATABASE_URL`, the entry point serves the source catalog, photos, filters, product pages, and account-free Instagram message preparation. The catalogue does not create enquiry records or enable account and Studio routes. With a database URL and a stable signing secret, it enables enquiry records, customer accounts, order requests, and the Studio.

For a fresh managed PostgreSQL deployment, grant a dedicated login `USAGE` and `CREATE` on the private `ayavi` schema, and set the login's default `search_path` to `ayavi`. Keep the schema outside Supabase's exposed Data API schemas. Do not grant URL access to browser clients or reuse a database owner credential. For an isolated preview, provision a separate login and `ayavi_preview` schema, and configure separate signing and setup secrets. Use the provider's session pooler and verify TLS on the database URL. The app uses `verify-full` and Supabase's published root certificate for Supabase pooler hosts. Enter the credentials as protected Vercel environment variables. A Vercel deployment needs a new build to pick up environment changes.

After release, the owner can redeem the private setup code at `/studio-admin/setup` and choose their own email and password. Subsequent setup requests return 404. The code should then be removed from Vercel. Verify that a customer can send an order request from a product page and see its status in their profile. Verify that the customer cannot access Studio routes. Keep regular backups of the managed database. A new PostgreSQL database starts with the committed catalog. Migrating records from an existing SQLite database is a separate data operation.

The Docker release can also use `server.py` and SQLite on a persistent volume. Use one active Flask origin per SQLite database.

After reviewing and authorizing publication:

1. Create a private GitHub repository. From the local repository, add it as `origin` and push the reviewed commit to a branch. Confirm the Actions checks.
   ```sh
   git remote add origin git@github.com:YOUR_ORG/AYAVI.git
   git switch -c release/ayavi-storefront
   git push -u origin release/ayavi-storefront
   ```

2. Start the Flask release on a host with a durable private volume. The supplied Dockerfile runs as non-root. Mount that volume at `/var/lib/ayavi` and grant UID 10001 write access. Set `AYAVI_SECRET_KEY`, leave `AYAVI_LOCAL_HTTP` unset, and terminate HTTPS at the host’s reverse proxy. Use a separate host or isolated volume for preview. Use host-level rate limits and restrict direct origin access when your hosting configuration supports it.
3. Serve the full application through the host’s HTTPS reverse proxy. Use separate preview and production databases. Verify cookies, POST redirects, uploaded images, CSRF, account access, and the request lifecycle before receiving customer data.
4. Set `AYAVI_PUBLIC_URL` on the production backend to the approved customer-facing origin. Verify canonical URLs, robots, sitemap and HTTPS. Keep a rollback to the previous Git revision and a tested database backup.

## Merchant integrations

| Area | Current behavior | Inputs needed for public commerce |
| --- | --- | --- |
| Prices, inventory and discounts | The three sourced designs are marked sold out. Customers can submit a tracked restock or custom request. | Verified SKU/variant stock, prices in INR or the merchant currency, tax rules, discount terms and fulfillment policy. Reserve available quantities atomically before charging, and release expired or failed reservations. |
| Hosted payments | No card data, payment collection, or paid-order status. | Merchant onboarding and test credentials. For India, evaluate Razorpay Standard Checkout and UPI. Create orders server-side with catalog totals, validate the checkout signature, verify captured status, verify raw-body webhook signatures, and deduplicate event IDs before enabling live payments. |
| Shipping | City and postcode are captured to ask for a quote. Admin status changes report progress. | Merchant pickup address, parcel weights, negotiated rates and courier account. For India, evaluate Shiprocket serviceability, rates and AWB tracking. Collect street addresses only after delivery is confirmed. |
| Email | Request confirmation and tracking are on-site. Newsletter opt-ins and support messages are stored for the studio. | Verified sender domain, transactional and marketing providers, notification templates, unsubscribe and suppression handling, retention policy and consent review. |
| Customer policy | Published dispatch estimate and fit information. Studio confirms terms. | Approved cancellation, returns, refund, privacy and exchange terms, with garment-specific fit charts and care instructions. |

Sources: [Vercel Git integration](https://vercel.com/docs/git), [Vercel external rewrites](https://vercel.com/docs/routing/rewrites), [Razorpay web checkout](https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/), [Razorpay webhook signature verification](https://github.com/razorpay/markdown-docs/blob/master/webhooks/validate-test.md), [Shiprocket API](https://apidocs.shiprocket.in/).
