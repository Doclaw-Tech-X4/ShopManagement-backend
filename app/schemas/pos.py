from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class CheckoutItemIn(BaseModel):
    product_id: int
    qty: Decimal = Field(gt=Decimal("0.000"))
    item_discount_pct: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"), le=Decimal("100.00"))


class CheckoutRequest(BaseModel):
    items: list[CheckoutItemIn] = Field(min_length=1)
    customer_id: int | None = None
    discount_pct: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"), le=Decimal("100.00"))
    payment_method: str = Field(default="M-Pesa", max_length=32)


class SaleItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: str
    unit: str
    qty: Decimal
    unit_price: Decimal
    unit_cost: Decimal
    discount_pct: Decimal
    line_total: Decimal


class SaleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    receipt_no: str
    customer_id: int | None
    customer_name: str
    subtotal: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    total: Decimal
    profit: Decimal
    payment_method: str
    status: str
    created_at: datetime
    items: list[SaleItemOut] = []


class HeldOrderCreate(BaseModel):
    items_json: list[dict]
    total: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"))


class HeldOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    hold_code: str
    items_json: list
    total: Decimal
    created_at: datetime