import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.catalog import PurchaseOrder, Supplier
from app.schemas.catalog import PurchaseOrderCreate, PurchaseOrderOut, SupplierCreate, SupplierOut
from app.services.inventory_service import receive_purchase_order

router = APIRouter(prefix="/api/suppliers", tags=["Suppliers & Purchase Orders"])


@router.get("", response_model=list[SupplierOut])
def list_suppliers(db: Session = Depends(get_db)):
    return db.query(Supplier).order_by(Supplier.id.desc()).all()


@router.post("", response_model=SupplierOut, status_code=status.HTTP_201_CREATED)
def create_supplier(payload: SupplierCreate, db: Session = Depends(get_db)):
    supplier = Supplier(
        name=payload.name.strip(),
        contact=payload.contact.strip() or "N/A",
        category=payload.category.strip() or "General",
    )
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return supplier


@router.get("/purchase-orders", response_model=list[PurchaseOrderOut])
def list_purchase_orders(db: Session = Depends(get_db)):
    return db.query(PurchaseOrder).order_by(PurchaseOrder.id.desc()).all()


@router.post("/purchase-orders", response_model=PurchaseOrderOut, status_code=status.HTTP_201_CREATED)
def create_purchase_order(payload: PurchaseOrderCreate, db: Session = Depends(get_db)):
    supplier = db.query(Supplier).filter(Supplier.id == payload.supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found")

    po = PurchaseOrder(
        po_number=f"PO-{secrets.token_hex(2).upper()}",
        supplier_id=payload.supplier_id,
        product_id=payload.product_id,
        qty=payload.qty,
        unit_cost=payload.unit_cost,
        batch_code=payload.batch_code,
        expiry_date=payload.expiry_date,
        status="Pending",
    )
    db.add(po)
    db.commit()
    db.refresh(po)
    return po


@router.post("/purchase-orders/{po_id}/receive", response_model=PurchaseOrderOut)
def receive_po(po_id: int, db: Session = Depends(get_db)):
    po = db.query(PurchaseOrder).filter(PurchaseOrder.id == po_id).first()
    if not po:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase order not found")

    try:
        receive_purchase_order(db, po)
        db.commit()
        db.refresh(po)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return po