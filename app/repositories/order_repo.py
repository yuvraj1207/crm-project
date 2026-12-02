import math
from datetime import datetime

from sqlalchemy import String, cast
from sqlalchemy.orm import Session

from app.db.models import Order, OrderStatusHistory


def get_by_id(db: Session, order_id: int) -> Order | None:
    return db.get(Order, order_id)


def list_all(db: Session) -> list[Order]:
    return db.query(Order).order_by(Order.id).all()


def list_paginated(
    db: Session,
    page: int = 1,
    limit: int = 10,
    search: str | None = None,
    status: str | None = None,
) -> dict:
    query = db.query(Order)
    if search and search.strip():
        term = search.strip()
        query = query.filter(cast(Order.id, String).contains(term))
    if status and status.strip() and status.strip().lower() != "all":
        query = query.filter(Order.status == status.strip())

    total = query.count()
    total_pages = max(1, math.ceil(total / limit)) if total > 0 else 1
    items = (
        query.order_by(Order.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
    }


def list_by_customer(db: Session, customer_id: int) -> list[Order]:
    return (
        db.query(Order)
        .filter_by(customer_id=customer_id)
        .order_by(Order.id)
        .all()
    )


def upsert(db: Session, order_id: int, fields: dict) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        order = Order(id=order_id)
        db.add(order)
    for key, value in fields.items():
        setattr(order, key, value)
    db.flush()
    return order


def add_history(db: Session, order_id: int, status: str, changed_at: datetime) -> None:
    db.add(OrderStatusHistory(order_id=order_id, status=status, changed_at=changed_at))


def history_for(db: Session, order_id: int) -> list[OrderStatusHistory]:
    return (
        db.query(OrderStatusHistory)
        .filter_by(order_id=order_id)
        .order_by(OrderStatusHistory.changed_at, OrderStatusHistory.id)
        .all()
    )
