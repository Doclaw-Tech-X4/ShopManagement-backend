from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import Boolean, DateTime, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Expense(Base):
    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="Utilities", nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class ShiftLog(Base):
    __tablename__ = "shift_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    staff_name: Mapped[str] = mapped_column(String(150), nullable=False)
    opening_cash: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    closing_cash: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="Open", nullable=False)
    opened_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PermissionSetting(Base):
    __tablename__ = "permission_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    can_apply_discounts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    can_refund_sales: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_view_reports: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class ShopSetting(Base):
    __tablename__ = "shop_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    shop_name: Mapped[str] = mapped_column(String(160), default="DukaGlass Electronics", nullable=False)
    location: Mapped[str] = mapped_column(String(200), default="Gatundu / Nairobi, Kenya", nullable=False)
    kra_pin: Mapped[str] = mapped_column(String(40), default="P051234567X", nullable=False)
    currency: Mapped[str] = mapped_column(String(16), default="KES", nullable=False)
    vat_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("16.00"), nullable=False)
    receipt_footer: Mapped[str] = mapped_column(
        String(255),
        default="Thank you for shopping with us!",
        nullable=False,
    )