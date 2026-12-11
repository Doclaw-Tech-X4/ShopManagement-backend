from decimal import Decimal
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.finance import ShopSetting
from app.schemas.finance import ShopSettingOut, ShopSettingUpdate

router = APIRouter(prefix="/api/settings", tags=["Shop Settings"])


def _get_or_create_settings(db: Session) -> ShopSetting:
    shop = db.query(ShopSetting).first()
    if not shop:
        shop = ShopSetting(
            shop_name="DukaGlass Electronics",
            location="Gatundu / Nairobi, Kenya",
            kra_pin="P051234567X",
            currency="KES",
            vat_rate=Decimal("16.00"),
            receipt_footer="Thank you for shopping with us!",
        )
        db.add(shop)
        db.commit()
        db.refresh(shop)
    return shop


@router.get("", response_model=ShopSettingOut)
def get_settings(db: Session = Depends(get_db)):
    return _get_or_create_settings(db)


@router.put("", response_model=ShopSettingOut)
def update_settings(payload: ShopSettingUpdate, db: Session = Depends(get_db)):
    shop = _get_or_create_settings(db)
    for key, val in payload.model_dump().items():
        setattr(shop, key, val)
    db.add(shop)
    db.commit()
    db.refresh(shop)
    return shop