from pydantic import BaseModel, Field


class Message(BaseModel):
    detail: str


class PaginatedMeta(BaseModel):
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
    total: int
    pages: int
