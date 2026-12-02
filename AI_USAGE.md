# AI Usage Log

Entries marked `[Reconstructed]` were reconstructed from git history and existing project files.

## [Reconstructed] Steps 0-4: Project Scaffold, Config, DB Models, and WooCommerce Client
- **Tool**: AI coding assistant
- **Purpose**: Initialize repository structure, `.gitignore`, `.env.example`, Pydantic settings, SQLAlchemy models, FastAPI lifespan, and initial WooCommerce client.
- **Key prompt**: Scaffold a layered FastAPI + SQLAlchemy CRM for WooCommerce with `Customer`, `Order`, `OrderStatusHistory`, `ProcessedEvent`, `SyncFailure`, and `AgentDraft` models.
- **Accepted / Changed**: Accepted layered structure (`api/`, `services/`, `repositories/`, `integrations/`, `schemas/`, `core/`, `db/`); later updated `config.py` and `client.py` to support real WooCommerce Consumer Key/Secret auth and `MockTransport` injection.

## [Reconstructed] Steps 5-8 (Initial): Customer Sync, Webhooks, Order History, and Reconciliation
- **Tool**: AI coding assistant
- **Purpose**: Implement customer sync, HMAC webhook signature check, idempotency, order status history with stale-event guard, retry helper, and customer reconciliation.
- **Key prompt**: Add webhook signature verification, order stale-event protection, and retry/reconciliation services.
- **Accepted / Changed**: Accepted base implementation; subsequently identified and fixed gaps in `SyncFailure` logging on reconcile, order reconciliation, `IntegrityError` handling for concurrent webhooks, 4xx non-retry filtering, and `db.flush()` in repository `upsert` calls.

## Step 8 (Finish) & Real WooCommerce Integration: Auth, Retry Filtering, and Order Reconciliation
- **Tool**: Antigravity CLI assistant
- **Purpose**: Add WooCommerce Consumer Key/Secret authentication, restrict retries to 5xx/network errors, handle concurrent webhook `IntegrityError`, add order reconciliation and `SyncFailure` logging, and remove `mock_woocommerce`.
- **Key prompt**: Finish Step 8, fix gaps 1-5, and replace mock_woocommerce with real WooCommerce REST API key support.
- **Accepted / Changed**: Added `woocommerce_consumer_key`/`woocommerce_consumer_secret` to `Settings` and `WooCommerceClient`, added `should_retry` to `retry_call`, added `reconcile_orders`/`reconcile_all`, and removed `mock_woocommerce/`.

## Step 9: AI Support Agent with Human Approval
- **Tool**: Antigravity CLI assistant
- **Purpose**: Implement read-only agent tools, prompt builder, `agent_service`, `agent_repo`, schemas, and `/agent/drafts` endpoints.
- **Key prompt**: Implement Step 9 AI support agent with OpenAI-compatible HTTP call, template fallback when `LLM_API_KEY` is missing, and approve/reject state checks.
- **Accepted / Changed**: Added `app/repositories/agent_repo.py` to honor the brief's rule that all SQL lives in `repositories/`, and enforced `409 Conflict` when approving/rejecting non-pending drafts.

## Step 10: Unit and End-to-End Pytest Suite
- **Tool**: Antigravity CLI assistant
- **Purpose**: Write unit tests and an end-to-end test using an isolated SQLite test database and `httpx.MockTransport`.
- **Key prompt**: Write pytest unit tests (signature, idempotency, order ordering, retry, approval rule) and E2E flow with simulated outage.
- **Accepted / Changed**: Running unit tests uncovered a missing `db.flush()` in `customer_repo.upsert` and `order_repo.upsert` under `autoflush=False`; fixed both repositories and verified all 9 tests pass.

## Step 11: Documentation and Task Runners
- **Tool**: Antigravity CLI assistant
- **Purpose**: Write `README.md`, `docs/ARCHITECTURE.md`, `docs/ASSUMPTIONS.md`, `AI_USAGE.md`, `Makefile`, and `scripts/tasks.ps1`.
- **Key prompt**: Document setup, WooCommerce API key creation, architecture, assumptions, AI usage, and Windows/Make task runners.
- **Accepted / Changed**: Kept setup to 5 commands and documented all design decisions and stretch items.
