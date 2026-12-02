from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class OrderStatusUpdateIn(BaseModel):
    status: Literal["pending", "processing", "completed", "cancelled", "refunded"]


class StatusHistoryOut(BaseModel):
    status: str
    changed_at: datetime


class OrderOut(BaseModel):
    id: int
    customer_id: int
    status: str
    total: str
    date_modified: datetime | None
    history: list[StatusHistoryOut]


class OrderListItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    status: str
    total: str
    date_modified: datetime | None


class PaginatedOrdersOut(BaseModel):
    items: list[OrderListItemOut]
    total: int
    page: int
    limit: int
    total_pages: int