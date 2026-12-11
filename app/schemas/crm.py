from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class CustomerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    phone: str = Field(default="N/A", max_length=40)


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    phone: str
    total_spent: Decimal
    visits: int
    points: int
    created_at: datetime