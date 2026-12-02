import logging

import httpx
from sqlalchemy.orm import Session

from app.agent import tools
from app.repositories import agent_repo

logger = logging.getLogger(__name__)


class DraftNotFoundError(Exception):
    pass


class CustomerNotFoundError(Exception):
    pass


class InvalidDraftStateError(Exception):
    pass


def _should_escalate(message_text: str) -> bool:
    lowered = message_text.lower()
    return any(keyword in lowered for keyword in tools.ESCALATION_KEYWORDS)


def _to_draft_dict(draft, used_fallback: bool = False, note: str | None = None) -> dict:
    return {
        "id": draft.id,
        "customer_id": draft.customer_id,
        "created_by_user_id": draft.created_by_user_id,
        "message_text": draft.message_text,
        "draft_text": draft.draft_text,
        "status": draft.status,
        "created_at": draft.created_at,
        "used_fallback": used_fallback,
        "note": note,
    }


def draft(
    db: Session,
    message_text: str,
    customer_id: int,
    transport: httpx.BaseTransport | None = None,
    created_by_user_id: int | None = None,
) -> dict:
    customer = tools.get_customer(db, customer_id)
    if customer is None:
        raise CustomerNotFoundError(f"Customer {customer_id} not found")

    orders = tools.get_orders(db, customer_id)
    escalated = _should_escalate(message_text)
    if escalated:
        tools.escalate(customer_id, "Customer message requires human review")

    draft_text, used_fallback, note = tools.draft_reply(
        customer,
        orders,
        message_text,
        escalated=escalated,
        transport=transport,
    )
    if escalated:
        escalation_note = "Escalation flagged for human review."
        note = f"{note} {escalation_note}" if note else escalation_note

    saved = agent_repo.create_draft(
        db,
        customer_id=customer_id,
        message_text=message_text,
        draft_text=draft_text,
        status="pending_approval",
        created_by_user_id=created_by_user_id,
    )
    return _to_draft_dict(saved, used_fallback=used_fallback, note=note)


def list_drafts(
    db: Session,
    status: str | None = None,
    created_by_user_id: int | None = None,
) -> list[dict]:
    drafts = agent_repo.list_drafts(
        db, status=status, created_by_user_id=created_by_user_id
    )
    results = []
    for item in drafts:
        note = None
        if item.status == "approved":
            note = "Approved; sending is a logged stub and was not dispatched externally."
        elif item.status == "rejected":
            note = "Rejected; no reply was sent."
        results.append(_to_draft_dict(item, note=note))
    return results


def _transition_draft(db: Session, draft_id: int, new_status: str) -> dict:
    existing = agent_repo.get_by_id(db, draft_id)
    if existing is None:
        raise DraftNotFoundError(f"Draft {draft_id} not found")
    if existing.status != "pending_approval":
        raise InvalidDraftStateError(
            f"Draft {draft_id} cannot change from '{existing.status}' to '{new_status}'"
        )
    updated = agent_repo.update_status(db, existing, new_status)
    return _to_draft_dict(updated)


def approve_draft(db: Session, draft_id: int) -> dict:
    result = _transition_draft(db, draft_id, "approved")
    logger.info(
        "STUB SEND: draft_id=%s customer_id=%s message_len=%s",
        result["id"],
        result["customer_id"],
        len(result["draft_text"]),
    )
    result["note"] = "Approved; sending is a logged stub and was not dispatched externally."
    return result


def reject_draft(db: Session, draft_id: int) -> dict:
    result = _transition_draft(db, draft_id, "rejected")
    result["note"] = "Rejected; no reply was sent."
    return result
