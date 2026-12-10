# QuickMart – AI-Powered Quick-Commerce Aggregator & Multi-Vendor Platform

**Stack:** Django 5 · Django REST Framework (ModelViewSets, token auth) · React 18 (Vite) · SQLite (default) or PostgreSQL/Supabase · Docker · GitHub Actions

## Run locally
```bash
# Terminal 1 – backend (keep running; it also hosts the mock quick-commerce sites)
cd backend
python -m venv venv && source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                      # Windows: copy .env.example .env
python manage.py migrate
python manage.py runserver

# Terminal 2 – same venv: demo data + first price collection
cd backend && python manage.py seed

# Terminal 3 – frontend
cd frontend && npm install && npm run dev                 # http://localhost:5173 (proxies /api to :8000)
```
Tests: `cd backend && python manage.py test` (8 tests). PostgreSQL: `pip install -r requirements-postgres.txt` and fill `POSTGRES_*` in `.env`, or `docker compose up --build`.

| Role | Login |
|---|---|
| Admin | admin / admin12345 (React `/admin`; Django admin at :8000/admin/) |
| Vendors | vendor1 / vendor123, vendor2 / vendor123 (approved); vendor3 / vendor123 (pending – approve as admin) |
| Customer | customer / customer123 |

## Task 1 – Price comparison (`/`)
Search, image, per-platform price, discount %, availability, delivery minutes, lowest available price highlighted, platform name, last-updated, sort (price/name), filters (platform, in-stock, min/max price).
API: `GET /api/comparison/products/?q=&sort=price_asc|price_desc|name&in_stock=1&platform=&min_price=&max_price=`

### Data extraction (`backend/comparison/`)
Real Blinkit/Zepto sites use Cloudflare/CAPTCHA and their terms restrict scraping, so this project does **not** circumvent them. It demonstrates every technique against built-in **mock storefronts** (`/mock/...`) and switches to real **permitted** sources (partner API / licensed feed) through `PLATFORM_SOURCES` in `.env`.

| Technique | File |
|---|---|
| requests, robots.txt check, delay, retries with backoff, `429 Retry-After` | `providers/base.py` |
| BeautifulSoup HTML parsing, `?page=N` pagination, malformed cards skipped | `providers/html.py` (mock Blinkit) |
| JSON parsing + cursor pagination (`next`) | `providers/json_api.py` (mock Zepto, BigBasket) |
| Playwright for JS-rendered pages where permitted | `providers/browser.py` (optional) |
| Product matching: normalise text, canonical sizes (`1 Ltr` = `1L`), same size required (500ml ≠ 1L), difflib ≥ 0.85 | `services.py` |
| Scheduled refresh | `manage.py refresh_prices` (cron `*/15 * * * *`), `manage.py run_scheduler`, admin "Refresh prices" button |

Show failure handling: `MOCK_FLAKY=1` (in `.env`, restart server) then `python manage.py refresh_prices` – 429s are retried, a broken card is skipped.

## Task 2 – Multi-vendor marketplace
Customer: listing, detail, search, category filter, cart, checkout, order history. Vendor: register (pending) → admin approves → CRUD own products, price + inventory, own order lines, status flow `placed → confirmed → shipped → delivered` (cancel restocks). Admin (React `/admin`): vendors approve/reject + commission, products, categories, all orders, settlements.
**Bonus:** checkout splits the order per vendor (`OrderItem`), computes `Commission` (rate, amount, vendor_payout), mock `Payment`; "Run settlement" pays out delivered, unsettled commissions per vendor (idempotent).

## Task 3 – Backend & database
```
User(role) 1─1 Vendor(status, commission_rate) 1─* Product *─1 Category ; Product 1─1 Inventory
User 1─* Order 1─* OrderItem *─1 Product, *─1 Vendor ; Order 1─1 Payment
OrderItem 1─1 Commission *─1 Settlement *─1 Vendor
Platform 1─* ProductPrice *─1 CatalogProduct
```
Endpoints: `/api/auth/{register,login,me}/` `/api/categories/` `/api/products/` `/api/vendors/{id}/approve|reject/` `/api/orders/` `/api/vendor/order-items/` `/api/settlements/{pending,run}/` `/api/comparison/{products,platforms,refresh}/`
- Roles: token auth + `IsAdminRole`, `IsApprovedVendor`; querysets scoped per role (other vendors' rows → 404).
- Validation in serializers (price > 0, stock ≥ 0, qty 1–100, duplicate cart lines, status transitions, password strength).
- Checkout: `transaction.atomic()` + `select_for_update()` on inventory (no overselling). Money is `Decimal`; price and commission rate are snapshotted.

## Task 4 – GitHub / AI / deployment
`.env.example`, `.gitignore`, GitHub Actions CI, Dockerfile + docker-compose (Postgres). Suggested commits: init project → accounts/roles → marketplace API → comparison providers → matching → tests → React UI → docker/CI.
Deploy: backend on Render/Railway + Postgres (`DEBUG=0`, `SECRET_KEY`, `ALLOWED_HOSTS`, gunicorn `config.wsgi`); frontend on Vercel/Netlify with `/api` rewritten to the backend.

## Known limitations
Mock payment gateway; client-side cart; image URLs only; no price history; tokens don't expire; matching is name+size based (production: brand/EAN); mock sites run in the same Django process.

## Deployment (Render + Vercel)
Backend (Render Web Service, root dir `backend`): build `pip install -r requirements.txt -r requirements-postgres.txt && python manage.py migrate && python manage.py seed --no-refresh`; start `gunicorn config.wsgi --workers 2`.
Env: `SECRET_KEY`, `DEBUG=0`, `ALLOWED_HOSTS=*`, `MOCK_BASE_URL=https://<backend>.onrender.com`, `POSTGRES_*` (Render/Supabase Postgres).
Then log in as admin on the site and click "Refresh prices".
Frontend (Vercel, root dir `frontend`, Vite preset): edit `vercel.json` and replace YOUR-BACKEND with the Render URL.
