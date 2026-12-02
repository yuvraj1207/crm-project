from app.db.database import SessionLocal, init_db
from app.services import sync_service


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        customers = sync_service.sync_customers(db)
        orders = sync_service.sync_orders(db)
    finally:
        db.close()
    print(f"Seed finished: customers={customers}, orders={orders}")


if __name__ == "__main__":
    main()
