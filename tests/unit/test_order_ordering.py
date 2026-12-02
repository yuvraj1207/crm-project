from app.repositories import customer_repo, order_repo
from app.services import order_service


def test_stale_order_event_ignored_and_newer_applied(db_session):
    customer_repo.upsert(db_session, 1, {"email": "asha@example.com"})
    db_session.commit()

    first = order_service.apply_order(
        db_session,
        {
            "id": 101,
            "customer_id": 1,
            "status": "processing",
            "total": "59.90",
            "date_modified": "2026-11-21T10:00:00",
        },
    )
    stale = order_service.apply_order(
        db_session,
        {
            "id": 101,
            "customer_id": 1,
            "status": "pending",
            "total": "59.90",
            "date_modified": "2026-11-21T09:00:00",
        },
    )
    newer = order_service.apply_order(
        db_session,
        {
            "id": 101,
            "customer_id": 1,
            "status": "completed",
            "total": "59.90",
            "date_modified": "2026-11-21T12:00:00",
        },
    )
    db_session.commit()

    assert first == "processed"
    assert stale == "stale"
    assert newer == "processed"

    order = order_repo.get_by_id(db_session, 101)
    assert order is not None
    assert order.status == "completed"
    history = order_repo.history_for(db_session, 101)
    assert [h.status for h in history] == ["processing", "completed"]
