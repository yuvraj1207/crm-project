import pytest

from app.repositories import customer_repo, order_repo
from app.services import agent_service
from app.services.agent_service import InvalidDraftStateError


def test_only_pending_drafts_can_be_approved_or_rejected(db_session, monkeypatch):
    monkeypatch.setattr("app.agent.tools.get_settings", lambda: type("S", (), {"llm_api_key": None})())
    customer_repo.upsert(db_session, 1, {"email": "asha@example.com", "first_name": "Asha"})
    order_repo.upsert(db_session, 101, {"customer_id": 1, "status": "processing", "total": "59.90"})
    db_session.commit()

    created = agent_service.draft(db_session, "Please refund my order #101", 1)
    assert created["status"] == "pending_approval"
    assert created["used_fallback"] is True

    approved = agent_service.approve_draft(db_session, created["id"])
    assert approved["status"] == "approved"

    with pytest.raises(InvalidDraftStateError):
        agent_service.approve_draft(db_session, created["id"])
    with pytest.raises(InvalidDraftStateError):
        agent_service.reject_draft(db_session, created["id"])

    second = agent_service.draft(db_session, "Where is my parcel?", 1)
    rejected = agent_service.reject_draft(db_session, second["id"])
    assert rejected["status"] == "rejected"

    with pytest.raises(InvalidDraftStateError):
        agent_service.approve_draft(db_session, second["id"])

    # Agent tools never alter orders or refunds
    assert order_repo.get_by_id(db_session, 101).status == "processing"
