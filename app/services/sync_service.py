import json

import httpx
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.integrations.woocommerce.client import WooCommerceClient
from app.integrations.woocommerce.signature import verify_signature
from app.repositories import customer_repo, event_repo, order_repo
from app.services import order_service


def to_customer_fields(raw: dict) -> dict:
    return {
        "email": raw["email"],
        "first_name": raw.get("first_name", ""),
        "last_name": raw.get("last_name", ""),
        "date_modified": order_service.parse_time(raw.get("date_modified")),
    }


def sync_one_customer(db: Session, raw: dict) -> bool:
    try:
        customer_repo.upsert(db, raw["id"], to_customer_fields(raw))
        return True
    except (KeyError, ValueError, TypeError) as exc:
        event_repo.record_sync_failure(db, "customer", str(raw.get("id")), str(exc))
        return False


def sync_one_order(db: Session, raw: dict) -> bool:
    try:
        return order_service.apply_order(db, raw) != "stale"
    except (KeyError, ValueError, TypeError) as exc:
        event_repo.record_sync_failure(db, "order", str(raw.get("id")), str(exc))
        return False


def _fetch_list(db: Session, entity_type: str, fetch_fn) -> list[dict]:
    try:
        return fetch_fn()
    except httpx.HTTPError as exc:
        event_repo.record_sync_failure(db, entity_type, "list", str(exc))
        db.commit()
        raise


def sync_customers(db: Session, client: WooCommerceClient | None = None) -> dict:
    client = client or WooCommerceClient()
    raw_customers = _fetch_list(db, "customer", client.list_customers)
    results = [sync_one_customer(db, raw) for raw in raw_customers]
    db.commit()
    return {"synced": results.count(True), "failed": results.count(False)}


def sync_orders(db: Session, client: WooCommerceClient | None = None) -> dict:
    client = client or WooCommerceClient()
    raw_orders = _fetch_list(db, "order", client.list_orders)
    results = [sync_one_order(db, raw) for raw in raw_orders]
    db.commit()
    return {"synced": results.count(True), "failed": results.count(False)}


def _needs_fix(local, raw: dict, fields_fn) -> bool:
    if local is None:
        return True
    try:
        fields = fields_fn(raw)
    except (KeyError, ValueError, TypeError):
        return True
    return any(getattr(local, key) != value for key, value in fields.items())


def reconcile_customers(db: Session, client: WooCommerceClient | None = None) -> dict:
    client = client or WooCommerceClient()
    remote = _fetch_list(db, "customer", client.list_customers)
    remote_ids = {raw["id"] for raw in remote}

    fixed = 0
    for raw in remote:
        local = customer_repo.get_by_id(db, raw["id"])
        if _needs_fix(local, raw, to_customer_fields) and sync_one_customer(db, raw):
            fixed += 1

    orphaned = [c.id for c in customer_repo.list_all(db) if c.id not in remote_ids]
    db.commit()
    return {"checked": len(remote), "fixed": fixed, "orphaned": orphaned}


def reconcile_orders(db: Session, client: WooCommerceClient | None = None) -> dict:
    client = client or WooCommerceClient()
    remote = _fetch_list(db, "order", client.list_orders)
    remote_ids = {raw["id"] for raw in remote}

    fixed = 0
    for raw in remote:
        local = order_repo.get_by_id(db, raw["id"])
        if _needs_fix(local, raw, order_service.to_order_fields) and sync_one_order(db, raw):
            fixed += 1

    orphaned = [o.id for o in order_repo.list_all(db) if o.id not in remote_ids]
    db.commit()
    return {"checked": len(remote), "fixed": fixed, "orphaned": orphaned}


def reconcile_all(db: Session, client: WooCommerceClient | None = None) -> dict:
    client = client or WooCommerceClient()
    return {
        "customers": reconcile_customers(db, client),
        "orders": reconcile_orders(db, client),
    }


def apply_event(db: Session, topic: str, payload: dict) -> str:
    if topic.startswith("customer.") and payload.get("id") is not None:
        sync_one_customer(db, payload)
        return "processed"
    if topic.startswith("order.") and payload.get("id") is not None:
        return order_service.apply_order(db, payload)
    return "ignored"


def handle_webhook(
    db: Session,
    secret: str,
    body: bytes,
    signature: str | None,
    event_id: str,
    topic: str,
) -> str:
    verify_signature(secret, body, signature)
    if event_repo.is_processed(db, event_id):
        return "duplicate"
    try:
        event_repo.mark_processed(db, event_id, topic)
        db.flush()
    except IntegrityError:
        db.rollback()
        return "duplicate"
    status = apply_event(db, topic, json.loads(body))
    db.commit()
    return status
