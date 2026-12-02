from sqlalchemy.orm import Session

from app.db.models import Customer
from app.repositories import customer_repo


def list_customers(db: Session) -> list[Customer]:
    return customer_repo.list_all(db)


def list_customers_paginated(
    db: Session,
    page: int = 1,
    limit: int = 10,
    search: str | None = None,
) -> dict:
    return customer_repo.list_paginated(db, page=page, limit=limit, search=search)


def get_customer(db: Session, customer_id: int) -> Customer | None:
    return customer_repo.get_by_id(db, customer_id)


def create_customer(db: Session, email: str, first_name: str, last_name: str) -> Customer:
    return customer_repo.create(db, email=email, first_name=first_name, last_name=last_name)


def update_customer(db: Session, customer: Customer, fields: dict) -> Customer:
    return customer_repo.update(db, customer, fields)


def can_delete_customer(db: Session, customer_id: int) -> bool:
    return not customer_repo.has_related_records(db, customer_id)


def delete_customer(db: Session, customer: Customer) -> None:
    customer_repo.delete(db, customer)