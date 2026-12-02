# Running and releasing AYAVI

For Phase 2 content management and Instagram enquiry setup, see [Studio handover](STUDIO.md).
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

## Release verification

```sh
python -m unittest discover -s tests -v
python -m compileall -q server.py catalog.py scripts tests
for file in *.js scripts/*.mjs tests/*.cjs; do node --check "$file" || exit 1; done
python scripts/build.py
```

The last command produces `dist/AYAVI-storefront.zip` without database files, environment secrets, cached dependencies, old archives, or the Git directory. CI runs source and server checks for pull requests. The browser suite uses an isolated origin and submits synthetic requests to it. See `docs/VERIFICATION.md`.

## GitHub and Vercel

Vercel runs `app.py` in read-only catalog mode. It renders the source catalog, photos, lookbook, collection filters, and product details from a fresh temporary database. Account, order, checkout, newsletter, and admin routes are unavailable. It does not load customer data or save submitted information.

The full storefront uses `server.py` and SQLite on a persistent volume. Use one active Flask origin per database. To run the full storefront across multiple instances or fully on Vercel, migrate to a managed database and object storage first.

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
