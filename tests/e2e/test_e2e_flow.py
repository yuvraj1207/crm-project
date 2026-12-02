import json

import httpx
import pytest

from app.api import agent as agent_api
from app.api import customers as customers_api
from app.api import orders as orders_api
from app.config import get_settings
from app.db.models import SyncFailure
from app.integrations.woocommerce.client import WooCommerceClient
from app.integrations.woocommerce.signature import compute_signature
from app.repositories import customer_repo
from app.schemas.agent import DraftCreateIn
from app.services import sync_service

CUSTOMERS = [
    {
        "id": 1,
        "email": "asha@example.com",
        "first_name": "Asha",
        "last_name": "Patel",
        "date_modified": "2026-11-20T10:15:00",
    },
    {
        "id": 2,
        "email": "ravi@example.com",
        "first_name": "Ravi",
        "last_name": "Kumar",
        "date_modified": "2026-11-22T09:00:00",
    },
]

ORDERS = [
    {
        "id": 101,
        "customer_id": 1,
        "status": "processing",
        "total": "59.90",
        "date_modified": "2026-11-21T08:00:00",
    },
]


def test_end_to_end_sync_webhook_outage_and_agent_approval(db_session, monkeypatch):
    monkeypatch.setattr("app.agent.tools.get_settings", lambda: type("S", (), {"llm_api_key": None})())
    secret = get_settings().woocommerce_webhook_secret

    state = {"outage_left": 0, "always_down": False}

    def wc_handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("authorization", "").startswith("Basic ")
        if state["always_down"] or state["outage_left"] > 0:
            if state["outage_left"] > 0:
                state["outage_left"] -= 1
            return httpx.Response(503, json={"error": "WooCommerce temporarily unavailable"})
        if request.url.path == "/wp-json/wc/v3/customers":
            return httpx.Response(200, json=CUSTOMERS)
        if request.url.path == "/wp-json/wc/v3/orders":
            return httpx.Response(200, json=ORDERS)
        return httpx.Response(404)

    wc_client = WooCommerceClient(
        base_url="https://store.example.com",
        consumer_key="ck_e2e",
        consumer_secret="cs_e2e",
        attempts=3,
        base_delay=0.001,
        transport=httpx.MockTransport(wc_handler),
    )

    # 1. Seed customers and orders
    assert sync_service.sync_customers(db_session, wc_client) == {"synced": 2, "failed": 0}
    assert sync_service.sync_orders(db_session, wc_client) == {"synced": 1, "failed": 0}
    assert len(customers_api.list_customers(db_session)) == 2

    # 2. Send webhook + duplicate webhook
    webhook_body = json.dumps(
        {
            "id": 101,
            "customer_id": 1,
            "status": "completed",
            "total": "59.90",
            "date_modified": "2026-11-25T12:00:00",
        }
    ).encode()
    sig = compute_signature(secret, webhook_body)
    assert sync_service.handle_webhook(db_session, secret, webhook_body, sig, "deliv-101", "order.updated") == "processed"
    assert sync_service.handle_webhook(db_session, secret, webhook_body, sig, "deliv-101", "order.updated") == "duplicate"

    order_view = orders_api.get_order(101, db_session)
    assert order_view["status"] == "completed"
    assert [h["status"] for h in order_view["history"]] == ["processing", "completed"]

    # 3. Simulated transient outage during reconciliation (2 x 503 then 200) + drift repair
    customer_repo.upsert(db_session, 1, {"email": "stale@example.com"})
    db_session.commit()
    state["outage_left"] = 2
    reconcile_result = sync_service.reconcile_customers(db_session, wc_client)
    assert reconcile_result == {"checked": 2, "fixed": 1, "orphaned": []}
    assert customers_api.get_customer(1, db_session).email == "asha@example.com"

    # 4. Persistent outage logs SyncFailure
    state["always_down"] = True
    with pytest.raises(httpx.HTTPStatusError):
        sync_service.reconcile_orders(db_session, wc_client)
    failures = db_session.query(SyncFailure).all()
    assert len(failures) == 1
    assert failures[0].entity_type == "order"

    # 5. AI support agent draft + human approval flow
    draft = agent_api.create_draft(
        DraftCreateIn(customer_id=1, message_text="Can you confirm my order status?"),
        db_session,
    )
    assert draft["status"] == "pending_approval"
    assert draft["used_fallback"] is True

    approved = agent_api.approve_draft(draft["id"], db_session)
    assert approved["status"] == "approved"
    assert orders_api.get_order(101, db_session)["status"] == "completed"
