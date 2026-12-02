# CRM for WooCommerce

A lightweight CRM backend built with FastAPI and SQLAlchemy that syncs customers and orders from a real WooCommerce store, processes signed webhooks idempotently, reconciles drift with retries, and drafts AI-assisted support replies requiring human approval.

## Setup (5 commands)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` to view the interactive API docs.

## WooCommerce API Key Setup

This project connects to a real WooCommerce REST API v3 store instead of fake/mock data.

You can create a WooCommerce API key by going to **WooCommerce -> Settings -> Advanced -> REST API -> Add Key**, entering a description, selecting a user, and choosing permissions (Read is sufficient for sync/reconciliation).

Copy the generated credentials into `.env`:

```env
WOOCOMMERCE_BASE_URL=https://your-store.example.com
WOOCOMMERCE_CONSUMER_KEY=ck_...
WOOCOMMERCE_CONSUMER_SECRET=cs_...
WOOCOMMERCE_WEBHOOK_SECRET=your-webhook-secret
```

Optional for AI replies (otherwise a template fallback is used):

```env
LLM_API_KEY=
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

## Demo Flow

1. **Seed customers and orders** from WooCommerce into SQLite (`app.db`):
   ```powershell
   python -m scripts.seed
   ```
2. **Start the API server**:
   ```powershell
   uvicorn app.main:app --reload
   ```
3. **Inspect synced records**:
   ```powershell
   curl.exe http://127.0.0.1:8000/customers
   curl.exe http://127.0.0.1:8000/orders/101
   ```
4. **Receive webhooks**: WooCommerce sends signed requests to `POST /webhooks/woocommerce` with `X-WC-Webhook-Signature`, `X-WC-Webhook-Delivery-ID`, and `X-WC-Webhook-Topic`. Duplicate delivery IDs return `{"status": "duplicate"}`, and older order events return `{"status": "stale"}`.
5. **Reconcile drift** (customers and orders, with exponential backoff on 5xx/network errors and failure logging to `sync_failures`):
   ```powershell
   python -m scripts.reconcile
   ```
6. **AI support draft + human approval**:
   ```powershell
   curl.exe -X POST http://127.0.0.1:8000/agent/drafts -H "Content-Type: application/json" -d "{\"customer_id\": 1, \"message_text\": \"Where is my order?\"}"
   curl.exe -X POST http://127.0.0.1:8000/agent/drafts/1/approve
   ```
   Approving or rejecting only updates the draft status (`pending_approval` -> `approved` or `rejected`). Sending is a logged stub.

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
- Outbound email/helpdesk integration to replace the logged send stub on draft approval.
- Minimal web dashboard for reviewing `sync_failures` and approving `agent_drafts`.
