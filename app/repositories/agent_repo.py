from datetime import datetime

from sqlalchemy.orm import Session

from app.db.models import AgentDraft


def create_draft(
    db: Session,
    customer_id: int,
    message_text: str,
    draft_text: str,
    status: str = "pending_approval",
) -> AgentDraft:
    draft = AgentDraft(
        customer_id=customer_id,
        message_text=message_text,
        draft_text=draft_text,
        status=status,
        created_at=datetime.now(),
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return draft


def get_by_id(db: Session, draft_id: int) -> AgentDraft | None:
    return db.get(AgentDraft, draft_id)


def update_status(db: Session, draft: AgentDraft, status: str) -> AgentDraft:
    draft.status = status
    db.commit()
    db.refresh(draft)
    return draft
