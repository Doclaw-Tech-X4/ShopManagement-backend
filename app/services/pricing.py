from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


def quantize_money(amount: Decimal) -> Decimal:
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def quantize_qty(qty: Decimal) -> Decimal:
    return qty.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


@dataclass
class ComputedLineItem:
    product_id: int
    product_name: str
    unit: str
    qty: Decimal
    unit_price: Decimal
    unit_cost: Decimal
    discount_pct: Decimal
    line_total: Decimal
    line_cost: Decimal


@dataclass
class CheckoutTotals:
    items: list[ComputedLineItem]
    subtotal: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    total: Decimal
    profit: Decimal


def calculate_checkout_totals(
    line_inputs: list[dict],
    cart_discount_pct: Decimal,
    vat_rate_pct: Decimal,
) -> CheckoutTotals:
    computed_items: list[ComputedLineItem] = []
    raw_subtotal = Decimal("0.00")
    total_cost = Decimal("0.00")

    for row in line_inputs:
        qty = quantize_qty(Decimal(str(row["qty"])))
        unit_price = quantize_money(Decimal(str(row["unit_price"])))
        unit_cost = quantize_money(Decimal(str(row["unit_cost"])))
        item_disc_pct = Decimal(str(row.get("item_discount_pct", "0.00")))

        gross_line = unit_price * qty
        item_discount = quantize_money(gross_line * (item_disc_pct / Decimal("100")))
        line_total = quantize_money(max(Decimal("0.00"), gross_line - item_discount))
        line_cost = quantize_money(unit_cost * qty)

        computed_items.append(
            ComputedLineItem(
                product_id=row["product_id"],
                product_name=row["product_name"],
                unit=row["unit"],
                qty=qty,
                unit_price=unit_price,
                unit_cost=unit_cost,
                discount_pct=item_disc_pct,
                line_total=line_total,
                line_cost=line_cost,
            )
        )
        raw_subtotal += line_total
        total_cost += line_cost

    raw_subtotal = quantize_money(raw_subtotal)
    discount_amount = quantize_money(raw_subtotal * (Decimal(str(cart_discount_pct)) / Decimal("100")))
    subtotal = quantize_money(max(Decimal("0.00"), raw_subtotal - discount_amount))
    tax_amount = quantize_money(subtotal * (Decimal(str(vat_rate_pct)) / Decimal("100")))
    total = quantize_money(subtotal + tax_amount)
    profit = quantize_money(subtotal - total_cost)

    return CheckoutTotals(
        items=computed_items,
        subtotal=subtotal,
        discount_amount=discount_amount,
        tax_amount=tax_amount,
        total=total,
        profit=profit,
    )