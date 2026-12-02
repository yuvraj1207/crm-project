from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.agent import DraftCreateIn, DraftOut
from app.services import agent_service
from app.services.agent_service import (
    CustomerNotFoundError,
    DraftNotFoundError,
    InvalidDraftStateError,
)

router = APIRouter(prefix="/agent", tags=["agent"])


@router.post("/drafts", response_model=DraftOut, status_code=201)
def create_draft(payload: DraftCreateIn, db: Session = Depends(get_db)):
    try:
        return agent_service.draft(db, payload.message_text, payload.customer_id)
    except CustomerNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/drafts/{draft_id}/approve", response_model=DraftOut)
def approve_draft(draft_id: int, db: Session = Depends(get_db)):
    try:
        return agent_service.approve_draft(db, draft_id)
    except DraftNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except InvalidDraftStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.post("/drafts/{draft_id}/reject", response_model=DraftOut)
def reject_draft(draft_id: int, db: Session = Depends(get_db)):
    try:
        return agent_service.reject_draft(db, draft_id)
    except DraftNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except InvalidDraftStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
