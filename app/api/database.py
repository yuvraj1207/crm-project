import math
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.db.database import get_db
from app.db.models import (
    AgentDraft,
    Customer,
    Order,
    OrderStatusHistory,
    ProcessedEvent,
    SyncFailure,
    User,
)

router = APIRouter(prefix="/database", tags=["database"])

ALLOWED_TABLES = {
    "customers": Customer,
    "orders": Order,
    "order_status_history": OrderStatusHistory,
    "processed_events": ProcessedEvent,
    "sync_failures": SyncFailure,
    "agent_drafts": AgentDraft,
    "users": User,
}

HIDDEN_COLUMNS = {"password_hash"}


def _visible_columns(model) -> list[str]:
    return [col.name for col in model.__table__.columns if col.name not in HIDDEN_COLUMNS]


def _serialize_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _serialize_row(model, row) -> dict[str, Any]:
    return {
        col: _serialize_value(getattr(row, col))
        for col in _visible_columns(model)
    }


@router.get("/tables")
def list_tables(
    db: Session = Depends(get_db),
    current_user: Annotated[User, Depends(require_roles("admin"))] = None,
):
    tables = []
    for name, model in ALLOWED_TABLES.items():
        tables.append(
            {
                "name": name,
                "row_count": db.query(model).count(),
                "columns": _visible_columns(model),
            }
        )
    return {"tables": tables}


@router.get("/tables/{table_name}")
def get_table_records(
    table_name: str,
    db: Session = Depends(get_db),
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
    current_user: Annotated[User, Depends(require_roles("admin"))] = None,
):
    model = ALLOWED_TABLES.get(table_name)
    if model is None:
        raise HTTPException(status_code=404, detail=f"Table '{table_name}' not found")

    total = db.query(model).count()
    total_pages = max(1, math.ceil(total / limit)) if total > 0 else 1
    rows = (
        db.query(model)
        .order_by(model.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "table": table_name,
        "columns": _visible_columns(model),
        "items": [_serialize_row(model, row) for row in rows],
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
    }
