from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import case, cast, func
from sqlalchemy.orm import Session
from sqlalchemy.types import DateTime

from app.models.enums import RecordType
from app.models.financial_record import FinancialRecord
from app.schemas.dashboard import (
    CategoryBreakdownItem,
    DashboardAnalytics,
    DashboardSummary,
    RecentActivityItem,
    TrendPoint,
)


def get_summary(db: Session) -> DashboardSummary:
    income = (
        db.query(func.coalesce(func.sum(FinancialRecord.amount), 0))
        .filter(FinancialRecord.deleted_at.is_(None), FinancialRecord.type == RecordType.INCOME)
        .scalar()
    )
    expense = (
        db.query(func.coalesce(func.sum(FinancialRecord.amount), 0))
        .filter(FinancialRecord.deleted_at.is_(None), FinancialRecord.type == RecordType.EXPENSE)
        .scalar()
    )
    inc_dec = Decimal(str(income or 0))
    exp_dec = Decimal(str(expense or 0))
    return DashboardSummary(total_income=inc_dec, total_expense=exp_dec, net_balance=inc_dec - exp_dec)


def get_category_breakdown(db: Session) -> list[CategoryBreakdownItem]:
    q = (
        db.query(
            FinancialRecord.category,
            func.coalesce(
                func.sum(case((FinancialRecord.type == RecordType.INCOME, FinancialRecord.amount), else_=0)),
                0,
            ).label("ti"),
            func.coalesce(
                func.sum(case((FinancialRecord.type == RecordType.EXPENSE, FinancialRecord.amount), else_=0)),
                0,
            ).label("te"),
        )
        .filter(FinancialRecord.deleted_at.is_(None))
        .group_by(FinancialRecord.category)
        .order_by(FinancialRecord.category)
    )
    out: list[CategoryBreakdownItem] = []
    for category, ti, te in q.all():
        ti_d = Decimal(str(ti))
        te_d = Decimal(str(te))
        out.append(
            CategoryBreakdownItem(
                category=category,
                total_income=ti_d,
                total_expense=te_d,
                net=ti_d - te_d,
            )
        )
    return out


def _trend_query(db: Session, trunc: str) -> list[tuple[date, Decimal, Decimal]]:
    period_expr = func.date_trunc(trunc, FinancialRecord.record_date).label("p")
    q = (
        db.query(
            func.coalesce(
                func.sum(case((FinancialRecord.type == RecordType.INCOME, FinancialRecord.amount), else_=0)),
                0,
            ).label("ti"),
            func.coalesce(
                func.sum(case((FinancialRecord.type == RecordType.EXPENSE, FinancialRecord.amount), else_=0)),
                0,
            ).label("te"),
        )
        .filter(FinancialRecord.deleted_at.is_(None))
        .group_by(period_expr)
        .order_by(period_expr)
    )
    rows: list[tuple[date, Decimal, Decimal]] = []
    for p, ti, te in q.all():
        d = p.date() if hasattr(p, "date") else p
        ti_d = Decimal(str(ti))
        te_d = Decimal(str(te))
        rows.append((d, ti_d, te_d))
    return rows


def get_weekly_trends(db: Session, *, weeks: int = 12) -> list[TrendPoint]:
    start = date.today() - timedelta(weeks=weeks)
    all_rows = _trend_query(db, "week")
    filtered = [r for r in all_rows if r[0] >= start]
    return [
        TrendPoint(period_start=a, total_income=b, total_expense=c, net=b - c) for a, b, c in filtered
    ]


def get_monthly_trends(db: Session, *, months: int = 24) -> list[TrendPoint]:
    start = date.today().replace(day=1)
    for _ in range(months - 1):
        if start.month == 1:
            start = start.replace(year=start.year - 1, month=12)
        else:
            start = start.replace(month=start.month - 1)
    all_rows = _trend_query(db, "month")
    filtered = [r for r in all_rows if r[0] >= start]
    return [
        TrendPoint(period_start=a, total_income=b, total_expense=c, net=b - c) for a, b, c in filtered
    ]

def get_recent_activity(db: Session, *, limit: int = 10) -> list[FinancialRecord]:
    return (
        db.query(FinancialRecord)
        .filter(FinancialRecord.deleted_at.is_(None))
        .order_by(FinancialRecord.record_date.desc(), FinancialRecord.created_at.desc())
        .limit(limit)
        .all()
    )

def get_full_analytics(db: Session) -> DashboardAnalytics:
    summary = get_summary(db)
    categories = get_category_breakdown(db)
    weekly = get_weekly_trends(db)
    monthly = get_monthly_trends(db)
    recent = get_recent_activity(db)
    return DashboardAnalytics(
        summary=summary,
        category_breakdown=categories,
        weekly_trends=weekly,
        monthly_trends=monthly,
        recent_activity=[RecentActivityItem.model_validate(r) for r in recent],
    )

