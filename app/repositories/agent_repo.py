from datetime import datetime

from sqlalchemy.orm import Session

from app.db.models import AgentDraft


def create_draft(
    db: Session,
    customer_id: int,
    message_text: str,
    draft_text: str,
    status: str = "pending_approval",
    created_by_user_id: int | None = None,
) -> AgentDraft:
    draft = AgentDraft(
        customer_id=customer_id,
        created_by_user_id=created_by_user_id,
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


def list_drafts(
    db: Session,
    status: str | None = None,
    created_by_user_id: int | None = None,
) -> list[AgentDraft]:
    query = db.query(AgentDraft)
    if status and status.strip() and status.strip().lower() != "all":
        query = query.filter(AgentDraft.status == status.strip())
    if created_by_user_id is not None:
        query = query.filter(AgentDraft.created_by_user_id == created_by_user_id)
    return query.order_by(AgentDraft.created_at.desc(), AgentDraft.id.desc()).all()


def update_status(db: Session, draft: AgentDraft, status: str) -> AgentDraft:
    draft.status = status
    db.commit()
    db.refresh(draft)
    return draft
