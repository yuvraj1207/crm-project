from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.db.database import get_db
from app.db.models import User
from app.schemas.customer import (
    CustomerCreateIn,
    CustomerOut,
    CustomerUpdateIn,
    PaginatedCustomersOut,
)
from app.schemas.order import OrderOut
from app.services import customer_service, order_service

router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("", response_model=PaginatedCustomersOut | list[CustomerOut])
def list_customers(
    db: Session = Depends(get_db),
    page: Annotated[int | None, Query(ge=1)] = None,
    limit: Annotated[int | None, Query(ge=1, le=100)] = None,
    search: Annotated[str | None, Query()] = None,
    current_user: Annotated[
        User, Depends(require_roles("admin", "manager", "support_agent"))
    ] = None,
):
    if page is None and limit is None and search is None:
        return customer_service.list_customers(db)
    return customer_service.list_customers_paginated(
        db,
        page=page or 1,
        limit=limit or 10,
        search=search,
    )


@router.post("", response_model=CustomerOut, status_code=201)
def create_customer(
    payload: CustomerCreateIn,
    db: Session = Depends(get_db),
    current_user: Annotated[User, Depends(require_roles("admin"))] = None,
):
    return customer_service.create_customer(
        db,
        email=payload.email.lower(),
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
    )


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: Annotated[
        User, Depends(require_roles("admin", "manager", "support_agent"))
    ] = None,
):
    customer = customer_service.get_customer(db, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


@router.patch("/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: int,
    payload: CustomerUpdateIn,
    db: Session = Depends(get_db),
    current_user: Annotated[User, Depends(require_roles("admin"))] = None,
):
    customer = customer_service.get_customer(db, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    fields = payload.model_dump(exclude_unset=True)
    if "email" in fields and fields["email"] is not None:
        fields["email"] = fields["email"].lower()
    return customer_service.update_customer(db, customer, fields)


@router.delete("/{customer_id}")
def delete_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: Annotated[User, Depends(require_roles("admin"))] = None,
):
    customer = customer_service.get_customer(db, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    if not customer_service.can_delete_customer(db, customer_id):
        raise HTTPException(
            status_code=409,
            detail="Cannot delete customer with existing orders or support drafts",
        )
    customer_service.delete_customer(db, customer)
    return {"status": "deleted", "id": customer_id}


@router.get("/{customer_id}/orders", response_model=list[OrderOut])
def get_customer_orders(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: Annotated[
        User, Depends(require_roles("admin", "manager", "support_agent"))
    ] = None,
):
    customer = customer_service.get_customer(db, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return order_service.list_customer_order_views(db, customer_id)