from app.db.database import SessionLocal, init_db
from app.services import sync_service


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        result = sync_service.reconcile_all(db)
    finally:
        db.close()
    print(f"Reconciliation finished: {result}")


if __name__ == "__main__":
    main()
