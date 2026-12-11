from datetime import datetime
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.finance import Expense
from app.schemas.finance import ExpenseCreate, ExpenseOut
from app.services.reports_service import build_financial_summary

router = APIRouter(prefix="/api/reports", tags=["Reports & Expenses"])


@router.get("/summary")
def get_summary(
    period: str = Query(default="all"),
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return build_financial_summary(db, period=period, start_date=start_date, end_date=end_date)


@router.get("/expenses", response_model=list[ExpenseOut])
def list_expenses(db: Session = Depends(get_db)):
    return db.query(Expense).order_by(Expense.id.desc()).all()


@router.post("/expenses", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def create_expense(payload: ExpenseCreate, db: Session = Depends(get_db)):
    expense = Expense(
        title=payload.title.strip(),
        category=payload.category.strip() or "Utilities",
        amount=payload.amount,
    )
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense