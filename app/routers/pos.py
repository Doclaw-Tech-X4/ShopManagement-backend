from decimal import Decimal
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.catalog import Product
from app.models.crm import Customer
from app.models.finance import ShopSetting
from app.models.pos import HeldOrder, Sale, SaleItem
from app.schemas.pos import CheckoutRequest, HeldOrderCreate, HeldOrderOut, SaleOut
from app.services.inventory_service import deduct_stock_for_sale
from app.services.loyalty_service import apply_sale_loyalty
from app.services.pricing import calculate_checkout_totals
from app.tasks.audit_tasks import check_low_stock_after_sale_task, log_sale_audit_task

router = APIRouter(prefix="/api/pos", tags=["POS & Checkout"])


@router.post("/checkout", response_model=SaleOut, status_code=status.HTTP_201_CREATED)
def checkout_order(
    payload: CheckoutRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    shop_setting = db.query(ShopSetting).first()
    vat_rate = shop_setting.vat_rate if shop_setting else Decimal("16.00")

    line_inputs: list[dict] = []
    for item in payload.items:
        product = db.query(Product).filter(Product.id == item.product_id).first()
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product {item.product_id} not found",
            )
        line_inputs.append(
            {
                "product_id": product.id,
                "product_name": product.name,
                "unit": product.unit,
                "qty": item.qty,
                "unit_price": product.price,
                "unit_cost": product.cost,
                "item_discount_pct": item.item_discount_pct,
            }
        )

    totals = calculate_checkout_totals(
        line_inputs=line_inputs,
        cart_discount_pct=payload.discount_pct,
        vat_rate_pct=vat_rate,
    )

    customer_name = "Walk-in Customer"
    if payload.customer_id is not None:
        customer = db.query(Customer).filter(Customer.id == payload.customer_id).first()
        if not customer:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
        customer_name = customer.name

    try:
        for line in totals.items:
            deduct_stock_for_sale(db, line.product_id, line.qty)

        apply_sale_loyalty(db, payload.customer_id, totals.total)

        receipt_no = f"RCP-{int(Decimal(str(hash(tuple(line.product_id for line in totals.items))) % 900000) + 100000)}"
        sale = Sale(
            receipt_no=receipt_no,
            customer_id=payload.customer_id,
            customer_name=customer_name,
            subtotal=totals.subtotal,
            discount_amount=totals.discount_amount,
            tax_amount=totals.tax_amount,
            total=totals.total,
            profit=totals.profit,
            payment_method=payload.payment_method,
            status="Completed",
        )
        db.add(sale)
        db.flush()

        for line in totals.items:
            db.add(
                SaleItem(
                    sale_id=sale.id,
                    product_id=line.product_id,
                    product_name=line.product_name,
                    unit=line.unit,
                    qty=line.qty,
                    unit_price=line.unit_price,
                    unit_cost=line.unit_cost,
                    discount_pct=line.discount_pct,
                    line_total=line.line_total,
                )
            )

        db.commit()
        db.refresh(sale)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception:
        db.rollback()
        raise

    touched_ids = [line.product_id for line in totals.items]
    background_tasks.add_task(check_low_stock_after_sale_task, touched_ids)
    background_tasks.add_task(
        log_sale_audit_task,
        sale.receipt_no,
        sale.total,
        sale.payment_method,
        sale.status,
    )
    return sale


@router.get("/held", response_model=list[HeldOrderOut])
def list_held_orders(db: Session = Depends(get_db)):
    return db.query(HeldOrder).order_by(HeldOrder.id.desc()).all()


@router.post("/held", response_model=HeldOrderOut, status_code=status.HTTP_201_CREATED)
def create_held_order(payload: HeldOrderCreate, db: Session = Depends(get_db)):
    import secrets

    hold = HeldOrder(
        hold_code=f"HOLD-{secrets.token_hex(2).upper()}",
        items_json=payload.items_json,
        total=payload.total,
    )
    db.add(hold)
    db.commit()
    db.refresh(hold)
    return hold


@router.delete("/held/{hold_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_held_order(hold_id: int, db: Session = Depends(get_db)):
    hold = db.query(HeldOrder).filter(HeldOrder.id == hold_id).first()
    if not hold:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Held order not found")
    db.delete(hold)
    db.commit()