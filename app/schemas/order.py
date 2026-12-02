from datetime import datetime

from pydantic import BaseModel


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