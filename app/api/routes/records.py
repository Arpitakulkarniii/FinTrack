from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin, require_analyst_or_admin
from app.db.session import get_db
from app.models.enums import RecordType
from app.models.user import User
from app.schemas.common import PaginatedMeta
from app.schemas.record import (
    FinancialRecordCreate,
    FinancialRecordListResponse,
    FinancialRecordOut,
    FinancialRecordUpdate,
    RecordListParams,
)
from app.services import record_service

router = APIRouter(prefix="/records", tags=["records"])


@router.get("", response_model=FinancialRecordListResponse)
def list_records(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_analyst_or_admin)],
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    category: str | None = Query(None),
    record_type: RecordType | None = Query(None, alias="type"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> FinancialRecordListResponse:
    params = RecordListParams(
        date_from=date_from,
        date_to=date_to,
        category=category,
        type=record_type,
        page=page,
        page_size=page_size,
    )
    rows, total = record_service.list_records(db, params, include_deleted=False)
    pages = (total + page_size - 1) // page_size if total else 0
    return FinancialRecordListResponse(
        items=[FinancialRecordOut.model_validate(r) for r in rows],
        meta=PaginatedMeta(page=page, page_size=page_size, total=total, pages=pages),
    )


@router.get("/{record_id}", response_model=FinancialRecordOut)
def get_record(
    record_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_analyst_or_admin)],
) -> FinancialRecordOut:
    r = record_service.get_record(db, record_id, include_deleted=False)
    return FinancialRecordOut.model_validate(r)


@router.post("", response_model=FinancialRecordOut, status_code=status.HTTP_201_CREATED)
def create_record(
    body: FinancialRecordCreate,
    db: Annotated[Session, Depends(get_db)],
    admin: Annotated[User, Depends(require_admin)],
) -> FinancialRecordOut:
    r = record_service.create_record(db, body, admin.id)
    return FinancialRecordOut.model_validate(r)


@router.patch("/{record_id}", response_model=FinancialRecordOut)
def update_record(
    record_id: UUID,
    body: FinancialRecordUpdate,
    db: Annotated[Session, Depends(get_db)],
    admin: Annotated[User, Depends(require_admin)],
) -> FinancialRecordOut:
    r = record_service.update_record(db, record_id, body, admin.id)
    return FinancialRecordOut.model_validate(r)


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(
    record_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    admin: Annotated[User, Depends(require_admin)],
) -> None:
    record_service.soft_delete_record(db, record_id, admin.id)
