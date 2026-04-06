from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field
from uuid import UUID
from app.models.enums import RecordType

class DashboardSummary(BaseModel):
    total_income: Decimal
    total_expense: Decimal
    net_balance: Decimal


class CategoryBreakdownItem(BaseModel):
    category: str
    total_income: Decimal = Field(default=Decimal("0"))
    total_expense: Decimal = Field(default=Decimal("0"))
    net: Decimal


class TrendPoint(BaseModel):
    period_start: date
    total_income: Decimal
    total_expense: Decimal
    net: Decimal

class RecentActivityItem(BaseModel):
    id: UUID
    amount: Decimal
    type: RecordType
    category: str
    record_date: date
    notes: str | None

    model_config = {"from_attributes": True}

class DashboardAnalytics(BaseModel):
    summary: DashboardSummary
    category_breakdown: list[CategoryBreakdownItem]
    weekly_trends: list[TrendPoint]
    monthly_trends: list[TrendPoint]
    recent_activity: list[RecentActivityItem]

class FullDashboardResponse(BaseModel):
    role: str
    summary: DashboardSummary
    analytics: DashboardAnalytics | None = None
    message: str | None = None
