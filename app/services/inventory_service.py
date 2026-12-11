import csv
import io
from decimal import Decimal
from sqlalchemy.orm import Session

from app.models.catalog import Batch, Product, PurchaseOrder
from app.services.pricing import quantize_money, quantize_qty


def deduct_stock_for_sale(db: Session, product_id: int, qty: Decimal) -> Product:
    product = db.query(Product).filter(Product.id == product_id).with_for_update().first()
    if not product:
        raise ValueError(f"Product {product_id} not found")

    clean_qty = quantize_qty(qty)
    if product.stock < clean_qty:
        raise ValueError(f"Insufficient stock for {product.name}")

    product.stock = quantize_qty(product.stock - clean_qty)
    db.add(product)
    return product


def restore_stock_for_refund(db: Session, product_id: int, qty: Decimal) -> Product | None:
    product = db.query(Product).filter(Product.id == product_id).with_for_update().first()
    if not product:
        return None

    product.stock = quantize_qty(product.stock + quantize_qty(qty))
    db.add(product)
    return product


def receive_purchase_order(db: Session, po: PurchaseOrder) -> Product:
    if po.status == "Received":
        raise ValueError("Purchase order already received")

    product = db.query(Product).filter(Product.id == po.product_id).with_for_update().first()
    if not product:
        raise ValueError("Target product not found")

    clean_qty = quantize_qty(po.qty)
    product.stock = quantize_qty(product.stock + clean_qty)
    if po.unit_cost > Decimal("0.00"):
        product.cost = quantize_money(po.unit_cost)
    db.add(product)

    batch = Batch(
        product_id=product.id,
        batch_code=po.batch_code or f"B-{po.po_number}",
        qty=clean_qty,
        unit_cost=quantize_money(po.unit_cost),
        expiry_date=po.expiry_date,
    )
    db.add(batch)

    po.status = "Received"
    db.add(po)
    return product


def import_products_from_csv(db: Session, csv_text: str) -> dict:
    reader = csv.DictReader(io.StringIO(csv_text))
    created = 0
    updated = 0

    for row in reader:
        sku = (row.get("sku") or "").strip()
        name = (row.get("name") or "").strip()
        if not sku or not name:
            continue

        existing = db.query(Product).filter(Product.sku == sku).first()
        price = quantize_money(Decimal(str(row.get("price") or "0")))
        cost = quantize_money(Decimal(str(row.get("cost") or "0")))
        stock = quantize_qty(Decimal(str(row.get("stock") or "0")))
        min_stock = quantize_qty(Decimal(str(row.get("min_stock") or row.get("minStock") or "5")))
        unit = (row.get("unit") or "pcs").strip()
        category = (row.get("category") or "General").strip()

        if existing:
            existing.name = name
            existing.category = category
            existing.unit = unit
            existing.cost = cost
            existing.price = price
            existing.stock = stock
            existing.min_stock = min_stock
            db.add(existing)
            updated += 1
        else:
            db.add(
                Product(
                    sku=sku,
                    name=name,
                    category=category,
                    unit=unit,
                    allow_decimal=unit.lower() in {"kg", "g", "l"},
                    cost=cost,
                    price=price,
                    stock=stock,
                    min_stock=min_stock,
                )
            )
            created += 1

    db.commit()
    return {"created": created, "updated": updated}