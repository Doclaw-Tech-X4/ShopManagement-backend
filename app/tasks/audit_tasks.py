import logging
from decimal import Decimal

from app.core.database import SessionLocal
from app.models.catalog import Product

logger = logging.getLogger("duka.tasks.audit")


def check_low_stock_after_sale_task(product_ids: list[int]) -> None:
    if not product_ids:
        return

    db = SessionLocal()
    try:
        products = db.query(Product).filter(Product.id.in_(product_ids)).all()
        for p in products:
            if p.stock <= p.min_stock:
                logger.warning(
                    "Low stock alert: SKU=%s Name=%s Stock=%s %s (Min=%s)",
                    p.sku,
                    p.name,
                    p.stock,
                    p.unit,
                    p.min_stock,
                )
    finally:
        db.close()


def log_sale_audit_task(receipt_no: str, total: Decimal, payment_method: str, status: str) -> None:
    logger.info(
        "Audit log | Receipt=%s | Status=%s | Payment=%s | Total=%s",
        receipt_no,
        status,
        payment_method,
        total,
    )