from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_analyst_or_admin
from app.db.session import get_db
from app.models.user import User
from app.services import dashboard_service
from app.schemas.dashboard import DashboardAnalytics, DashboardSummary, FullDashboardResponse
from app.models.enums import UserRole

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
) -> DashboardSummary:
    """All authenticated roles: viewers see only aggregate totals (F7)."""
    return dashboard_service.get_summary(db)


@router.get("/analytics", response_model=DashboardAnalytics)
def dashboard_analytics(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_analyst_or_admin)],
) -> DashboardAnalytics:
    """Admin and analyst: income/expense totals, category breakdown, weekly and monthly trends (F6)."""
    return dashboard_service.get_full_analytics(db)

@router.get("/full", response_model=FullDashboardResponse)
def full_dashboard(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> FullDashboardResponse:
    """Single endpoint — role-aware full dashboard."""
    data = dashboard_service.get_full_dashboard(db, current_user.role)
    return FullDashboardResponse(**data)