# Architecture

## Layer Responsibilities

- `app/api/`: FastAPI route handlers (`auth.py`, `users.py`, `customers.py`, `orders.py`, `database.py`). Validates HTTP inputs, injects DB sessions and auth dependencies, calls `services/`, and returns Pydantic schemas (`schemas/`).
- `app/static/`: Static HTML/CSS/JS single-page application (`index.html`, `styles.css`, `app.js`) served at `/` and `/static`.
- `app/services/`: Business logic and transaction boundaries (`customer_service.py`, `order_service.py`, `sync_service.py`). Coordinates `repositories/` and `integrations/`.
- `app/repositories/`: SQLAlchemy queries and persistence (`customer_repo.py`, `order_repo.py`, `event_repo.py`).
- `app/integrations/woocommerce/`: External WooCommerce REST client (`client.py`) with HTTP Basic Auth and retries, plus HMAC-SHA256 signature verification (`signature.py`).
- `app/schemas/`: Pydantic v2 request/response DTOs (`auth.py`, `customer.py`, `order.py`).
- `app/core/`: Cross-cutting utilities including auth dependencies (`deps.py`), password hashing and token helpers (`security.py`), and exponential backoff retry (`retry.py`).
- `app/db/`: SQLAlchemy engine/session setup (`database.py`) and ORM table definitions (`models.py`).

## Sync and Reconciliation Flow

1. Initial Seed (`scripts/seed.py`): Seeds local demo records or calls `sync_service.sync_customers` and `sync_service.sync_orders`, which fetch records from WooCommerce via `WooCommerceClient` (with Consumer Key/Secret Basic Auth) and upsert them locally.
2. Atomic Idempotency: `sync_service.handle_webhook` checks `processed_events` for the delivery ID and flushes the new `ProcessedEvent` row inside the transaction; if a concurrent request races and hits the unique constraint (`IntegrityError`), it rolls back and returns `{"status": "duplicate"}`.
3. Order Stale-Event Protection: For order updates, `order_service.apply_order` compares incoming `date_modified` against the stored `Order.date_modified`. Older events are ignored (`"stale"`), while newer or initial status changes append a row to `order_status_history`.
4. Reconciliation (`scripts/reconcile.py`): Calls `sync_service.reconcile_all`, fetching remote customers and orders and repairing any drifted local fields while reporting orphaned local IDs.
5. Retries and Failure Logging: `WooCommerceClient` retries 5xx responses and `httpx.RequestError` network/timeout failures via `retry_call` (skipping 4xx errors). If retries are exhausted or a payload is invalid, `event_repo.record_sync_failure` logs the failure to `sync_failures`.
