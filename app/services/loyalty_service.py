from decimal import Decimal
from sqlalchemy.orm import Session

from app.models.crm import Customer
from app.services.pricing import quantize_money


def apply_sale_loyalty(db: Session, customer_id: int | None, sale_total: Decimal) -> Customer | None:
    if not customer_id:
        return None

    customer = db.query(Customer).filter(Customer.id == customer_id).with_for_update().first()
    if not customer:
        return None

    earned_points = max(0, int(sale_total // Decimal("100")))
    customer.total_spent = quantize_money(customer.total_spent + sale_total)
    customer.visits += 1
    customer.points += earned_points
    db.add(customer)
    return customer


def revert_sale_loyalty(db: Session, customer_id: int | None, sale_total: Decimal) -> Customer | None:
    if not customer_id:
        return None

    customer = db.query(Customer).filter(Customer.id == customer_id).with_for_update().first()
    if not customer:
        return None

    deduct_points = max(0, int(sale_total // Decimal("100")))
    customer.total_spent = quantize_money(max(Decimal("0.00"), customer.total_spent - sale_total))
    customer.visits = max(0, customer.visits - 1)
    customer.points = max(0, customer.points - deduct_points)
    db.add(customer)
    return customer