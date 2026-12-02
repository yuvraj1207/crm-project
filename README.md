# CRM for WooCommerce

A CRM web application and REST API built with FastAPI, SQLAlchemy, and SQLite for managing WooCommerce customers, orders, users, and database records, with WooCommerce REST API sync and reconciliation scripts.

## Setup (5 commands)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` in your browser to access the CRM web console.

## WooCommerce API Key Setup

This project connects to a WooCommerce REST API v3 store.

Create an API key in WooCommerce by going to WooCommerce -> Settings -> Advanced -> REST API -> Add Key, entering a description, selecting a user, and choosing permissions (Read is sufficient for sync and reconciliation).

Copy the generated credentials into `.env`:

```env
WOOCOMMERCE_BASE_URL=https://your-store.example.com
WOOCOMMERCE_CONSUMER_KEY=ck_...
WOOCOMMERCE_CONSUMER_SECRET=cs_...
WOOCOMMERCE_WEBHOOK_SECRET=your-webhook-secret
```

## Features and Usage

1. Seed demo data or sync from WooCommerce into SQLite (`app.db`):
   ```powershell
   python -m scripts.seed
   ```
2. Start the API server and web console:
   ```powershell
   uvicorn app.main:app --reload
   ```
3. Web Console (`/`):
   - Role-based access for `admin`, `manager`, and `support_agent` accounts.
   - Dashboard overview, customer management, order status tracking, database explorer, and user management.
4. Reconcile drift between local records and WooCommerce (with exponential backoff on 5xx/network errors and failure logging to `sync_failures`):
   ```powershell
   python -m scripts.reconcile
   ```

## Running Tests

Tests use an isolated temporary SQLite database and `httpx.MockTransport` (never `app.db` or a live store):

```powershell
pytest -v
```

Windows PowerShell helper commands are also available via `.\scripts\tasks.ps1 <task>` (`install`, `seed`, `run`, `reconcile`, `test`, `demo`).

## Stretch Goals

- WooCommerce REST API pagination (`page` / `per_page`) for stores with more than 100 customers or orders.
- OAuth 1.0a signature support for plain HTTP (non-HTTPS) WooCommerce installations.
- Scheduled background reconciliation job instead of manual `scripts/reconcile.py` runs.
