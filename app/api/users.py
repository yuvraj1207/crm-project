from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.core.security import hash_password
from app.db.database import get_db
from app.db.models import User
from app.schemas.auth import UserCreateIn, UserOut, UserUpdateIn

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    current_user: Annotated[User, Depends(require_roles("admin"))] = None,
):
    return db.query(User).order_by(User.id).all()


@router.post("", response_model=UserOut, status_code=201)
def create_user(
    payload: UserCreateIn,
    db: Session = Depends(get_db),
    current_user: Annotated[User, Depends(require_roles("admin"))] = None,
):
    existing = (
        db.query(User)
        .filter((User.username == payload.username.strip()) | (User.email == payload.email.lower()))
        .first()
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="Username or email already exists")

    user = User(
        username=payload.username.strip(),
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        role=payload.role,
        password_hash=hash_password(payload.password),
        is_active=True,
        created_at=datetime.now(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdateIn,
    db: Session = Depends(get_db),
    current_user: Annotated[User, Depends(require_roles("admin"))] = None,
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.role is not None:
        if current_user and user.id == current_user.id and payload.role != "admin":
            raise HTTPException(status_code=400, detail="Cannot remove your own admin role")
        user.role = payload.role
    if payload.is_active is not None:
        if current_user and user.id == current_user.id and not payload.is_active:
            raise HTTPException(status_code=400, detail="Cannot deactivate your own account")
        user.is_active = payload.is_active
    if payload.password is not None:
        user.password_hash = hash_password(payload.password)

    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: Annotated[User, Depends(require_roles("admin"))] = None,
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if current_user and user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")

    db.delete(user)
    db.commit()
    return {"status": "deleted", "id": user_id}
