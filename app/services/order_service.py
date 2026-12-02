from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.repositories import order_repo


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is not None:
        return dt.astimezone(UTC).replace(tzinfo=None)
    return dt


def is_stale(existing_time: datetime | None, incoming_time: datetime | None) -> bool:
    return existing_time is not None and incoming_time is not None and incoming_time < existing_time


def to_order_fields(raw: dict) -> dict:
    return {
        "customer_id": raw["customer_id"],
        "status": raw["status"],
        "total": str(raw.get("total", "0.00")),
        "date_modified": parse_time(raw.get("date_modified")),
    }


def apply_order(db: Session, raw: dict) -> str:
    order_id = raw["id"]
    fields = to_order_fields(raw)
    incoming_time = fields["date_modified"]
    existing = order_repo.get_by_id(db, order_id)
    if existing and is_stale(existing.date_modified, incoming_time):
        return "stale"

    new_status = fields["status"]
    if existing is None or existing.status != new_status:
        order_repo.add_history(db, order_id, new_status, incoming_time or datetime.now())

    order_repo.upsert(db, order_id, fields)
    return "processed"


def _to_order_view(db: Session, order) -> dict:
    history = order_repo.history_for(db, order.id)
    return {
        "id": order.id,
        "customer_id": order.customer_id,
        "status": order.status,
        "total": order.total,
        "date_modified": order.date_modified,
        "history": [{"status": h.status, "changed_at": h.changed_at} for h in history],
    }


def get_order_view(db: Session, order_id: int) -> dict | None:
    order = order_repo.get_by_id(db, order_id)
    if order is None:
        return None
    return _to_order_view(db, order)


def list_orders_paginated(
    db: Session,
    page: int = 1,
    limit: int = 10,
    search: str | None = None,
    status: str | None = None,
) -> dict:
    return order_repo.list_paginated(
        db, page=page, limit=limit, search=search, status=status
    )


def list_customer_order_views(db: Session, customer_id: int) -> list[dict]:
    orders = order_repo.list_by_customer(db, customer_id)
    return [_to_order_view(db, order) for order in orders]


def update_order_status(db: Session, order_id: int, new_status: str) -> dict | None:
    order = order_repo.get_by_id(db, order_id)
    if order is None:
        return None
    now = datetime.now()
    if order.status != new_status:
        order_repo.add_history(db, order_id, new_status, now)
    order.status = new_status
    order.date_modified = now
    db.commit()
    return _to_order_view(db, order)
