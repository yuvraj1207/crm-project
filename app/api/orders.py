from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.db.database import get_db
from app.db.models import User
from app.schemas.order import OrderOut, OrderStatusUpdateIn, PaginatedOrdersOut
from app.services import order_service

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("", response_model=PaginatedOrdersOut)
def list_orders(
    db: Session = Depends(get_db),
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    search: Annotated[str | None, Query()] = None,
    status: Annotated[str | None, Query()] = None,
    current_user: Annotated[
        User, Depends(require_roles("admin", "manager", "support_agent"))
    ] = None,
):
    return order_service.list_orders_paginated(
        db,
        page=page,
        limit=limit,
        search=search,
        status=status,
    )


@router.get("/{order_id}", response_model=OrderOut)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: Annotated[
        User, Depends(require_roles("admin", "manager", "support_agent"))
    ] = None,
):
    view = order_service.get_order_view(db, order_id)
    if view is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return view


@router.patch("/{order_id}/status", response_model=OrderOut)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdateIn,
    db: Session = Depends(get_db),
    current_user: Annotated[User, Depends(require_roles("admin"))] = None,
):
    view = order_service.update_order_status(db, order_id, payload.status)
    if view is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return view