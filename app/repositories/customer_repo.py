from sqlalchemy.orm import Session

from app.db.models import Customer


def get_by_id(db: Session, customer_id: int) -> Customer | None:
    return db.get(Customer, customer_id)


def list_all(db: Session) -> list[Customer]:
    return db.query(Customer).order_by(Customer.id).all()


def upsert(db: Session, customer_id: int, fields: dict) -> Customer:
    customer = db.get(Customer, customer_id)
    if customer is None:
        customer = Customer(id=customer_id)
        db.add(customer)
    for key, value in fields.items():
        setattr(customer, key, value)
    db.flush()
    return customer