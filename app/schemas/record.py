from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import AliasChoices, BaseModel, Field

from app.models.enums import RecordType
from app.schemas.common import PaginatedMeta


class FinancialRecordBase(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    type: RecordType
    category: str = Field(min_length=1, max_length=128)
    record_date: date
    notes: str | None = Field(None, max_length=5000)


class FinancialRecordCreate(FinancialRecordBase):
    pass


class FinancialRecordUpdate(BaseModel):
    amount: Decimal | None = Field(None, gt=0, max_digits=18, decimal_places=2)
    type: RecordType | None = None
    category: str | None = Field(None, min_length=1, max_length=128)
    record_date: date | None = None
    notes: str | None = Field(None, max_length=5000)


class FinancialRecordOut(BaseModel):
    id: UUID
    amount: Decimal
    type: RecordType
    category: str
    record_date: date
    notes: str | None
    created_by_id: UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class RecordListParams(BaseModel):
    date_from: date | None = None
    date_to: date | None = None
    category: str | None = None
    record_type: RecordType | None = Field(
        default=None,
        validation_alias=AliasChoices("type", "record_type"),
    )
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class FinancialRecordListResponse(BaseModel):
    items: list[FinancialRecordOut]
    meta: PaginatedMeta
