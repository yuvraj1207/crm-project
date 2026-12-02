# Architecture

## Layer Responsibilities

- `app/api/`: FastAPI route handlers (`customers.py`, `orders.py`, `webhooks.py`, `agent.py`). Validates HTTP inputs, injects DB sessions, calls `services/`, and returns Pydantic schemas (`schemas/`). Never returns SQLAlchemy models or contains SQL.
- `app/services/`: Business logic and transaction boundaries (`customer_service.py`, `order_service.py`, `sync_service.py`, `agent_service.py`). Coordinates `repositories/`, `integrations/`, and `agent/`.
- `app/repositories/`: All SQLAlchemy queries and persistence (`customer_repo.py`, `order_repo.py`, `event_repo.py`, `agent_repo.py`).
- `app/integrations/woocommerce/`: External WooCommerce REST client (`client.py`) with HTTP Basic Auth and retries, plus HMAC-SHA256 webhook signature verification (`signature.py`).
- `app/agent/`: Read-only context tools (`tools.py`: `get_customer`, `get_orders`, `draft_reply`, `escalate`) and prompt templates (`prompts.py`). Tools never alter orders or issue refunds.
- `app/schemas/`: Pydantic v2 request/response DTOs.
- `app/core/`: Cross-cutting utilities such as exponential backoff retry (`retry.py`).
- `app/db/`: SQLAlchemy engine/session setup (`database.py`) and ORM table definitions (`models.py`).

## Sync and Reconciliation Flow

1. **Initial Seed (`scripts/seed.py`)**: Calls `sync_service.sync_customers` and `sync_service.sync_orders`, which fetch records from WooCommerce via `WooCommerceClient` (with Consumer Key/Secret Basic Auth) and upsert them locally.
2. **Webhook Ingestion (`POST /webhooks/woocommerce`)**: Verifies the `X-WC-Webhook-Signature` HMAC-SHA256 header against `WOOCOMMERCE_WEBHOOK_SECRET`, returning `401` on mismatch.
3. **Atomic Idempotency**: Checks `processed_events` for `X-WC-Webhook-Delivery-ID` and flushes the new `ProcessedEvent` row inside the transaction; if a concurrent request races and hits the unique constraint (`IntegrityError`), it rolls back and returns `{"status": "duplicate"}`.
4. **Order Stale-Event Protection**: For `order.*` webhooks, `order_service.apply_order` compares incoming `date_modified` against the stored `Order.date_modified`. Older events are ignored (`"stale"`), while newer or initial status changes append a row to `order_status_history`.
5. **Reconciliation (`scripts/reconcile.py`)**: Calls `sync_service.reconcile_all`, fetching remote customers and orders and repairing any drifted local fields while reporting orphaned local IDs.
6. **Retries and Failure Logging**: `WooCommerceClient` retries 5xx responses and `httpx.RequestError` network/timeout failures via `retry_call` (skipping 4xx errors). If retries are exhausted or a payload is invalid, `event_repo.record_sync_failure` logs the failure to `sync_failures`.
