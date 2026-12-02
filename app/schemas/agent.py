from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DraftCreateIn(BaseModel):
    customer_id: int
    message_text: str = Field(min_length=1)


class DraftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    created_by_user_id: int | None = None
    message_text: str
    draft_text: str
    status: str
    created_at: datetime
    used_fallback: bool = False
    note: str | None = None
