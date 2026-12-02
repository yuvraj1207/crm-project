from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.db.database import get_db
from app.db.models import User
from app.schemas.agent import DraftCreateIn, DraftOut
from app.services import agent_service
from app.services.agent_service import (
    CustomerNotFoundError,
    DraftNotFoundError,
    InvalidDraftStateError,
)

router = APIRouter(prefix="/agent", tags=["agent"])


@router.get("/drafts", response_model=list[DraftOut])
def list_drafts(
    db: Session = Depends(get_db),
    status: Annotated[str | None, Query()] = None,
    current_user: Annotated[
        User, Depends(require_roles("admin", "manager", "support_agent"))
    ] = None,
):
    owner_id = (
        current_user.id
        if current_user is not None and current_user.role == "support_agent"
        else None
    )
    return agent_service.list_drafts(db, status=status, created_by_user_id=owner_id)


@router.post("/drafts", response_model=DraftOut, status_code=201)
def create_draft(
    payload: DraftCreateIn,
    db: Session = Depends(get_db),
    current_user: Annotated[
        User, Depends(require_roles("admin", "manager", "support_agent"))
    ] = None,
):
    try:
        owner_id = current_user.id if current_user is not None else None
        return agent_service.draft(
            db,
            payload.message_text,
            payload.customer_id,
            created_by_user_id=owner_id,
        )
    except CustomerNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/drafts/{draft_id}/approve", response_model=DraftOut)
def approve_draft(
    draft_id: int,
    db: Session = Depends(get_db),
    current_user: Annotated[User, Depends(require_roles("admin", "manager"))] = None,
):
    try:
        return agent_service.approve_draft(db, draft_id)
    except DraftNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except InvalidDraftStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.post("/drafts/{draft_id}/reject", response_model=DraftOut)
def reject_draft(
    draft_id: int,
    db: Session = Depends(get_db),
    current_user: Annotated[User, Depends(require_roles("admin", "manager"))] = None,
):
    try:
        return agent_service.reject_draft(db, draft_id)
    except DraftNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except InvalidDraftStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
