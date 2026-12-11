from datetime import datetime, timedelta, timezone
from decimal import Decimal
from sqlalchemy.orm import Session

from app.models.catalog import Product
from app.models.finance import Expense
from app.models.pos import Sale
from app.services.pricing import quantize_money


def get_period_window(
    period: str = "all",
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> tuple[datetime | None, datetime | None]:
    now = datetime.now(timezone.utc)
    today_start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)

    if period == "today":
        return today_start, now
    if period == "7d":
        return today_start - timedelta(days=6), now
    if period == "30d":
        return today_start - timedelta(days=29), now
    if period == "this_month":
        return datetime(now.year, now.month, 1, tzinfo=timezone.utc), now
    if period == "custom":
        return start_date, end_date
    return None, None


def build_financial_summary(
    db: Session,
    period: str = "all",
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> dict:
    start_dt, end_dt = get_period_window(period, start_date, end_date)

    sales_query = db.query(Sale)
    expenses_query = db.query(Expense)

    if start_dt:
        sales_query = sales_query.filter(Sale.created_at >= start_dt)
        expenses_query = expenses_query.filter(Expense.created_at >= start_dt)
    if end_dt:
        sales_query = sales_query.filter(Sale.created_at <= end_dt)
        expenses_query = expenses_query.filter(Expense.created_at <= end_dt)

    sales = sales_query.all()
    expenses = expenses_query.all()
    products = db.query(Product).all()

    active_sales = [s for s in sales if s.status != "Refunded"]
    refunded_sales = [s for s in sales if s.status == "Refunded"]

    gross_revenue = quantize_money(sum((s.total for s in active_sales), Decimal("0.00")))
    gross_profit = quantize_money(sum((s.profit for s in active_sales), Decimal("0.00")))
    total_expenses = quantize_money(sum((e.amount for e in expenses), Decimal("0.00")))
    net_profit = quantize_money(gross_profit - total_expenses)
    refunded_total = quantize_money(sum((s.total for s in refunded_sales), Decimal("0.00")))
    low_stock_count = sum(1 for p in products if p.stock <= p.min_stock)

    payment_breakdown: dict[str, Decimal] = {}
    for method in ("M-Pesa", "Cash", "Card"):
        payment_breakdown[method] = quantize_money(
            sum((s.total for s in active_sales if s.payment_method == method), Decimal("0.00"))
        )

    return {
        "period": period,
        "gross_revenue": gross_revenue,
        "gross_profit": gross_profit,
        "total_expenses": total_expenses,
        "net_profit": net_profit,
        "refunded_total": refunded_total,
        "completed_orders": len(active_sales),
        "refunded_orders": len(refunded_sales),
        "low_stock_count": low_stock_count,
        "payment_breakdown": payment_breakdown,
    }