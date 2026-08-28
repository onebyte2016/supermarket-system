# Multi-Branch Supermarket Inventory & Custom Accounting Ledger System

A working foundation for the system described in the project proposal: Docker Compose
running PostgreSQL, a Django REST API (inventory, POS, purchasing, and a fully
custom double-entry accounting ledger), and a Next.js frontend.

This is a **scaffold, not a finished product** — the ledger, posting engine, and
core data model are built out and tested end-to-end, but production concerns
(offline POS sync, hardware integration, full auth/permission rules, extensive
UI) are left as next steps. See "What's next" below.

## Architecture

```
supermarket-system/
├── docker-compose.yml
├── .env.example
├── backend/            Django REST API
│   └── apps/
│       ├── accounts/    Custom User model with roles (cashier, branch/regional manager, HQ)
│       ├── branches/    Branch/warehouse model — the scoping unit for everything else
│       ├── inventory/   Items, per-branch stock levels (weighted-avg cost), batches,
│       │                 wastage movements, inter-branch stock transfers
│       ├── purchasing/  Suppliers, purchase orders, goods receipts, supplier payments
│       ├── pos/         Tills, till sessions (cash-up/variance), sales, payments
│       └── ledger/      THE CUSTOM LEDGER: chart of accounts, immutable journal
│                         entries, the posting engine, consolidated reporting
└── frontend/           Next.js app (App Router, TypeScript, Tailwind)
    └── src/app/
        ├── login/
        ├── dashboard/   Consolidated trial balance + branch list
        ├── pos/         Till session open/close, cart, checkout
        └── inventory/   Stock levels by branch
```

## How the ledger works

Every business event goes through `backend/apps/ledger/posting_engine.py`, the
single place that turns an event into a balanced double-entry journal entry:

- `post_sale` — till sale → revenue, COGS, inventory reduction, cash/card/mobile clearing
- `post_goods_receipt` — supplier delivery → inventory asset increase, accounts payable
- `post_stock_transfer` — inter-branch transfer → inventory moves branch to branch, no revenue impact
- `post_wastage` — spoilage/breakage/theft → inventory write-off expensed to the branch
- `post_till_variance` — cash-up over/short → posted to a variance account
- `post_supplier_payment` — clears accounts payable against cash/bank

Every `Account` can be branch-scoped (`branch` set) or consolidated (`branch=None`),
linked via `base_code` (e.g. every branch's "Cash on Hand" shares `base_code="1010"`)
and `parent` (rolling up to the consolidated account). The trial-balance endpoint
(`GET /api/ledger/reports/trial-balance/`) demonstrates the roll-up.

Journal entries are **immutable** once posted — corrections go through
`JournalEntry.reverse()`, which creates a reversing entry rather than editing history.

This has been smoke-tested end-to-end (branch → chart of accounts → sale → stock
deduction at weighted-average cost → balanced ledger entries → till cash-up → variance
posting) and it works correctly.

## Getting started

```bash
cp .env.example .env        # adjust secrets/passwords as needed
docker compose up --build
```

This starts:
- Postgres on `localhost:5432`
- Django API on `http://localhost:8000` (admin at `/admin/`)
- Next.js frontend on `http://localhost:3000`

Then, in a second terminal:

```bash
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py createsuperuser
```

Log into `http://localhost:8000/admin/` and:

1. Create at least one `Branch` (e.g. code `LAG-01`, not a warehouse).
2. Run the chart-of-accounts seeder so the branch has ledger accounts to post to:
   ```bash
   docker compose exec backend python manage.py seed_chart_of_accounts
   ```
3. Create a `Category` and `Item`, and a `StockLevel` for that item at the branch
   (or use goods receipts through the API once a supplier/PO exist).
4. Create a `Till` for the branch.
5. Create a user with `role=CASHIER` and that branch as their home branch.

Then sign in at `http://localhost:3000/login` with that user, open a till session
under **Point of Sale**, and ring up a sale — you'll see it reflected immediately
in the **Dashboard**'s consolidated trial balance.

## API surface

All endpoints are under `/api/` and require a JWT (`POST /api/auth/token/` with
`username`/`password`). Key endpoints:

- `/api/branches/`
- `/api/inventory/items/`, `/stock-levels/`, `/batches/`, `/movements/`, `/transfers/`
- `/api/purchasing/suppliers/`, `/purchase-orders/`, `/goods-receipts/` (`POST .../confirm/` to post),
  `/payments/` (`POST .../confirm/` to post)
- `/api/pos/tills/`, `/sessions/` (`POST .../close/` to cash up), `/sales/` (`POST .../complete/` to post)
- `/api/ledger/accounts/`, `/entries/` (read-only + `POST .../reverse/`), `/periods/`,
  `/reports/trial-balance/?branch=<id>`

## What's next (not yet built)

This scaffold deliberately stops short of a few things called out in the proposal
as needing real design decisions with you first:

- **Offline-capable POS** — the current POS page requires a live connection to the
  Django API. Making it work through connectivity outages needs a local-first data
  layer (e.g. IndexedDB) and a sync/conflict-resolution service — a substantial
  piece of work best scoped once you confirm connectivity conditions per branch.
- **Fine-grained permissions** — roles exist on the User model, but most API views
  currently just require "any authenticated user." Branch-scoped permission checks
  (a cashier only sees their own branch/till) still need to be added.
- **Hardware integration** — barcode scanner, receipt printer, and card terminal
  integration are not implemented; the POS page currently uses a product-grid tap
  instead of a scan input.
- **Tax module** — the proposal's configurable tax engine isn't built yet; sales
  currently post at face value with no tax line.
- **Tests** — the flow was validated manually via Django shell; no automated test
  suite exists yet.

## Local development without Docker (optional)

Backend:
```bash
cd backend
pip install -r requirements.txt
export DATABASE_URL=sqlite:///db.sqlite3   # or point at a local Postgres
python manage.py migrate
python manage.py runserver
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```
