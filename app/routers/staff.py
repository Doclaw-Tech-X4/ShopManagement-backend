from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.finance import PermissionSetting, ShiftLog
from app.schemas.finance import (
    PermissionUpdate,
    ShiftCloseRequest,
    ShiftOpenRequest,
    ShiftOut,
)

router = APIRouter(prefix="/api/staff", tags=["Staff, Permissions & Shifts"])


def _get_or_create_permissions(db: Session) -> PermissionSetting:
    perm = db.query(PermissionSetting).first()
    if not perm:
        perm = PermissionSetting(
            can_apply_discounts=True,
            can_refund_sales=False,
            can_view_reports=False,
        )
        db.add(perm)
        db.commit()
        db.refresh(perm)
    return perm


@router.get("/permissions", response_model=PermissionUpdate)
def get_permissions(db: Session = Depends(get_db)):
    return _get_or_create_permissions(db)


@router.put("/permissions", response_model=PermissionUpdate)
def update_permissions(payload: PermissionUpdate, db: Session = Depends(get_db)):
    perm = _get_or_create_permissions(db)
    perm.can_apply_discounts = payload.can_apply_discounts
    perm.can_refund_sales = payload.can_refund_sales
    perm.can_view_reports = payload.can_view_reports
    db.add(perm)
    db.commit()
    db.refresh(perm)
    return perm


@router.get("/shifts", response_model=list[ShiftOut])
def list_shifts(db: Session = Depends(get_db)):
    return db.query(ShiftLog).order_by(ShiftLog.id.desc()).all()


@router.post("/shifts/open", response_model=ShiftOut, status_code=status.HTTP_201_CREATED)
def open_shift(payload: ShiftOpenRequest, db: Session = Depends(get_db)):
    existing_open = db.query(ShiftLog).filter(ShiftLog.status == "Open").first()
    if existing_open:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An active shift is already open",
        )

    shift = ShiftLog(
        staff_name=payload.staff_name.strip(),
        opening_cash=payload.opening_cash,
        status="Open",
    )
    db.add(shift)
    db.commit()
    db.refresh(shift)
    return shift


@router.post("/shifts/{shift_id}/close", response_model=ShiftOut)
def close_shift(shift_id: int, payload: ShiftCloseRequest, db: Session = Depends(get_db)):
    shift = db.query(ShiftLog).filter(ShiftLog.id == shift_id).first()
    if not shift:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shift not found")
    if shift.status == "Closed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Shift is already closed")

    shift.closing_cash = payload.closing_cash
    shift.status = "Closed"
    shift.closed_at = datetime.now(timezone.utc)
    db.add(shift)
    db.commit()
    db.refresh(shift)
    return shift