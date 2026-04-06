from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.financial_record import FinancialRecord
from app.schemas.record import FinancialRecordCreate, FinancialRecordUpdate, RecordListParams
from app.services import audit_service


def _filtered_query(db: Session, include_deleted: bool):
    q = db.query(FinancialRecord)
    if not include_deleted:
        q = q.filter(FinancialRecord.deleted_at.is_(None))
    return q


def list_records(
    db: Session,
    params: RecordListParams,
    *,
    include_deleted: bool = False,
) -> tuple[list[FinancialRecord], int]:
    q = _filtered_query(db, include_deleted)

    if params.date_from is not None:
        q = q.filter(FinancialRecord.record_date >= params.date_from)
    if params.date_to is not None:
        q = q.filter(FinancialRecord.record_date <= params.date_to)
    if params.category:
        q = q.filter(FinancialRecord.category.ilike(f"%{params.category.strip()}%"))
    if params.record_type is not None:
        q = q.filter(FinancialRecord.type == params.record_type)

    total = q.count()
    rows = (
        q.order_by(FinancialRecord.record_date.desc(), FinancialRecord.created_at.desc())
        .offset((params.page - 1) * params.page_size)
        .limit(params.page_size)
        .all()
    )
    return rows, total


def get_record(db: Session, record_id: UUID, *, include_deleted: bool = False) -> FinancialRecord:
    q = db.query(FinancialRecord).filter(FinancialRecord.id == record_id)
    if not include_deleted:
        q = q.filter(FinancialRecord.deleted_at.is_(None))
    rec = q.first()
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return rec


def create_record(db: Session, data: FinancialRecordCreate, creator_id: UUID) -> FinancialRecord:
    row = FinancialRecord(
        amount=data.amount,
        type=data.type,
        category=data.category.strip(),
        record_date=data.record_date,
        notes=data.notes,
        created_by_id=creator_id,
    )
    db.add(row)
    db.flush()
    audit_service.write_audit(
        db,
        user_id=creator_id,
        action="record.create",
        entity_type="financial_record",
        entity_id=str(row.id),
        details={"amount": str(row.amount), "type": row.type.value, "category": row.category},
    )
    db.commit()
    db.refresh(row)
    return row


def update_record(db: Session, record_id: UUID, data: FinancialRecordUpdate, actor_id: UUID) -> FinancialRecord:
    row = get_record(db, record_id, include_deleted=False)
    if data.amount is not None:
        row.amount = data.amount
    if data.type is not None:
        row.type = data.type
    if data.category is not None:
        row.category = data.category.strip()
    if data.record_date is not None:
        row.record_date = data.record_date
    if data.notes is not None:
        row.notes = data.notes
    #row.updated_at = datetime.now(timezone.utc)

    audit_service.write_audit(
        db,
        user_id=actor_id,
        action="record.update",
        entity_type="financial_record",
        entity_id=str(row.id),
        details=None,
    )
    db.commit()
    db.refresh(row)
    return row


def soft_delete_record(db: Session, record_id: UUID, actor_id: UUID) -> None:
    row = get_record(db, record_id, include_deleted=False)
    row.deleted_at = datetime.now(timezone.utc)
    audit_service.write_audit(
        db,
        user_id=actor_id,
        action="record.soft_delete",
        entity_type="financial_record",
        entity_id=str(row.id),
        details=None,
    )
    db.commit()
