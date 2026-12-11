from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=160)
    category: str = Field(default="General", max_length=80)
    unit: str = Field(default="pcs", max_length=24)
    allow_decimal: bool = False
    cost: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"))
    price: Decimal = Field(gt=Decimal("0.00"))
    stock: Decimal = Field(default=Decimal("0.000"), ge=Decimal("0.000"))
    min_stock: Decimal = Field(default=Decimal("5.000"), ge=Decimal("0.000"))


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    category: str | None = Field(default=None, max_length=80)
    unit: str | None = Field(default=None, max_length=24)
    allow_decimal: bool | None = None
    cost: Decimal | None = Field(default=None, ge=Decimal("0.00"))
    price: Decimal | None = Field(default=None, gt=Decimal("0.00"))
    stock: Decimal | None = Field(default=None, ge=Decimal("0.000"))
    min_stock: Decimal | None = Field(default=None, ge=Decimal("0.000"))


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    category: str
    unit: str
    allow_decimal: bool
    cost: Decimal
    price: Decimal
    stock: Decimal
    min_stock: Decimal
    created_at: datetime


class BatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    batch_code: str
    qty: Decimal
    unit_cost: Decimal
    expiry_date: date | None
    received_at: datetime


class SupplierCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    contact: str = Field(default="N/A", max_length=120)
    category: str = Field(default="General", max_length=80)


class SupplierOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    contact: str
    category: str
    created_at: datetime


class PurchaseOrderCreate(BaseModel):
    supplier_id: int
    product_id: int
    qty: Decimal = Field(gt=Decimal("0.000"))
    unit_cost: Decimal = Field(ge=Decimal("0.00"))
    batch_code: str | None = Field(default=None, max_length=64)
    expiry_date: date | None = None


class PurchaseOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    po_number: str
    supplier_id: int
    product_id: int
    qty: Decimal
    unit_cost: Decimal
    batch_code: str | None
    expiry_date: date | None
    status: str
    created_at: datetime