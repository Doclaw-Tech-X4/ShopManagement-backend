from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.pos import Sale
from app.schemas.pos import SaleOut
from app.services.inventory_service import restore_stock_for_refund
from app.services.loyalty_service import revert_sale_loyalty
from app.tasks.audit_tasks import log_sale_audit_task

router = APIRouter(prefix="/api/sales", tags=["Sales & Refunds"])


@router.get("", response_model=list[SaleOut])
def list_sales(db: Session = Depends(get_db)):
    return db.query(Sale).order_by(Sale.id.desc()).all()


@router.post("/{receipt_no}/refund", response_model=SaleOut)
def refund_sale(
    receipt_no: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    sale = db.query(Sale).filter(Sale.receipt_no == receipt_no).with_for_update().first()
    if not sale:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sale not found")
    if sale.status == "Refunded":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Sale already refunded")

    for item in sale.items:
        restore_stock_for_refund(db, item.product_id, item.qty)

    revert_sale_loyalty(db, sale.customer_id, sale.total)
    sale.status = "Refunded"
    db.add(sale)
    db.commit()
    db.refresh(sale)

    background_tasks.add_task(
        log_sale_audit_task,
        sale.receipt_no,
        sale.total,
        sale.payment_method,
        sale.status,
    )
    return sale