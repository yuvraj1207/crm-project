from sqlalchemy.orm import Session

from app.db.models import Customer
from app.repositories import customer_repo


def list_customers(db: Session) -> list[Customer]:
    return customer_repo.list_all(db)


def get_customer(db: Session, customer_id: int) -> Customer | None:
    return customer_repo.get_by_id(db, customer_id)