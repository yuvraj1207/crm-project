import math

from datetime import datetime

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.db.models import AgentDraft, Customer, Order


def get_by_id(db: Session, customer_id: int) -> Customer | None:
    return db.get(Customer, customer_id)


def list_all(db: Session) -> list[Customer]:
    return db.query(Customer).order_by(Customer.id).all()


def list_paginated(
    db: Session,
    page: int = 1,
    limit: int = 10,
    search: str | None = None,
) -> dict:
    query = db.query(Customer)
    if search and search.strip():
        term = search.strip()
        pattern = f"%{term}%"
        filters = [
            Customer.first_name.ilike(pattern),
            Customer.last_name.ilike(pattern),
            Customer.email.ilike(pattern),
        ]
        if term.isdigit():
            filters.append(Customer.id == int(term))
        query = query.filter(or_(*filters))

    total = query.count()
    total_pages = max(1, math.ceil(total / limit)) if total > 0 else 1
    items = (
        query.order_by(Customer.id)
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


def upsert(db: Session, customer_id: int, fields: dict) -> Customer:
    customer = db.get(Customer, customer_id)
    if customer is None:
        customer = Customer(id=customer_id)
        db.add(customer)
    for key, value in fields.items():
        setattr(customer, key, value)
    db.flush()
    return customer


def create(db: Session, email: str, first_name: str, last_name: str) -> Customer:
    max_id = db.query(func.max(Customer.id)).scalar() or 1000
    next_id = max(1001, max_id + 1)
    customer = Customer(
        id=next_id,
        email=email,
        first_name=first_name,
        last_name=last_name,
        date_modified=datetime.now(),
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer


def update(db: Session, customer: Customer, fields: dict) -> Customer:
    for key, value in fields.items():
        if value is not None:
            setattr(customer, key, value)
    customer.date_modified = datetime.now()
    db.commit()
    db.refresh(customer)
    return customer


def has_related_records(db: Session, customer_id: int) -> bool:
    has_orders = db.query(Order.id).filter_by(customer_id=customer_id).first() is not None
    has_drafts = db.query(AgentDraft.id).filter_by(customer_id=customer_id).first() is not None
    return has_orders or has_drafts


def delete(db: Session, customer: Customer) -> None:
    db.delete(customer)
    db.commit()