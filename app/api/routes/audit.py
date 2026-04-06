from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin
from app.db.session import get_db
from app.models.user import User
from app.schemas.audit import AuditLogListResponse, AuditLogOut
from app.schemas.common import PaginatedMeta
from app.services import audit_service

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("", response_model=AuditLogListResponse)
def list_audit_logs(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_admin)],
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
) -> AuditLogListResponse:
    rows, total = audit_service.list_audit_logs(db, page=page, page_size=page_size)
    pages = (total + page_size - 1) // page_size if total else 0
    return AuditLogListResponse(
        items=[AuditLogOut.model_validate(r) for r in rows],
        meta=PaginatedMeta(page=page, page_size=page_size, total=total, pages=pages),
    )
