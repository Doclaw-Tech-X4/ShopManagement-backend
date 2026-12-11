from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class ExpenseCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    category: str = Field(default="Utilities", max_length=64)
    amount: Decimal = Field(gt=Decimal("0.00"))


class ExpenseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: str
    amount: Decimal
    created_at: datetime


class ShiftOpenRequest(BaseModel):
    staff_name: str = Field(min_length=1, max_length=150)
    opening_cash: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"))


class ShiftCloseRequest(BaseModel):
    closing_cash: Decimal = Field(ge=Decimal("0.00"))


class ShiftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    staff_name: str
    opening_cash: Decimal
    closing_cash: Decimal | None
    status: str
    opened_at: datetime
    closed_at: datetime | None


class PermissionUpdate(BaseModel):
    can_apply_discounts: bool
    can_refund_sales: bool
    can_view_reports: bool


class ShopSettingUpdate(BaseModel):
    shop_name: str = Field(min_length=1, max_length=160)
    location: str = Field(min_length=1, max_length=200)
    kra_pin: str = Field(max_length=40)
    currency: str = Field(min_length=1, max_length=16)
    vat_rate: Decimal = Field(ge=Decimal("0.00"), le=Decimal("100.00"))
    receipt_footer: str = Field(max_length=255)


class ShopSettingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shop_name: str
    location: str
    kra_pin: str
    currency: str
    vat_rate: Decimal
    receipt_footer: str