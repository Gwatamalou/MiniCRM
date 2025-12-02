from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import DealStage, DealStatus


class DealBase(BaseModel):
    title: str
    amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    currency: str = "USD"


class DealCreate(DealBase):
    contact_id: int
    status: DealStatus = DealStatus.NEW
    stage: DealStage = DealStage.QUALIFICATION


class DealUpdate(BaseModel):
    title: str | None = None
    amount: Decimal | None = Field(default=None, ge=0)
    currency: str | None = None
    status: DealStatus | None = None
    stage: DealStage | None = None


class DealResponse(DealBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    contact_id: int
    owner_id: int
    status: DealStatus
    stage: DealStage
    created_at: datetime
    updated_at: datetime
