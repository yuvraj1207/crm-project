import json

from sqlalchemy.exc import IntegrityError

from app.db.models import Customer, ProcessedEvent
from app.integrations.woocommerce.signature import compute_signature
from app.repositories import event_repo
from app.services import sync_service


def test_duplicate_webhook_returns_duplicate(db_session):
    secret = "secret"
    body = json.dumps(
        {
            "id": 1,
            "email": "asha@example.com",
            "first_name": "Asha",
            "last_name": "Patel",
            "date_modified": "2026-11-20T10:15:00",
        }
    ).encode()
    sig = compute_signature(secret, body)

    first = sync_service.handle_webhook(db_session, secret, body, sig, "evt-1", "customer.created")
    second = sync_service.handle_webhook(db_session, secret, body, sig, "evt-1", "customer.created")

    assert first == "processed"
    assert second == "duplicate"
    assert db_session.query(Customer).count() == 1
    assert db_session.query(ProcessedEvent).count() == 1


def test_concurrent_unique_constraint_returns_duplicate(db_session, monkeypatch):
    secret = "secret"
    body = json.dumps({"id": 2, "email": "ravi@example.com"}).encode()
    sig = compute_signature(secret, body)

    # Pre-insert event_id so flush hits unique constraint even if pre-check is bypassed
    event_repo.mark_processed(db_session, "evt-race", "customer.created")
    db_session.commit()
    monkeypatch.setattr(event_repo, "is_processed", lambda db, eid: False)

    result = sync_service.handle_webhook(db_session, secret, body, sig, "evt-race", "customer.created")
    assert result == "duplicate"
    assert db_session.query(Customer).count() == 0
    assert isinstance(IntegrityError("dup", {}, Exception()), IntegrityError)
