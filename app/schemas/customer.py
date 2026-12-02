from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class CustomerCreateIn(BaseModel):
    email: str = Field(min_length=3, max_length=255, pattern=EMAIL_PATTERN)
    first_name: str = Field(default="", max_length=100)
    last_name: str = Field(default="", max_length=100)


class CustomerUpdateIn(BaseModel):
    email: str | None = Field(default=None, min_length=3, max_length=255, pattern=EMAIL_PATTERN)
    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    first_name: str
    last_name: str
    date_modified: datetime | None


class PaginatedCustomersOut(BaseModel):
    items: list[CustomerOut]
    total: int
    page: int
    limit: int
    total_pages: int