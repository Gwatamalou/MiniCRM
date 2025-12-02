from decimal import Decimal

from pydantic import BaseModel

from app.models.enums import DealStage, DealStatus


class DealStatusSummary(BaseModel):
    status: DealStatus
    count: int
    total_amount: Decimal


class DealsSummaryResponse(BaseModel):
    by_status: list[DealStatusSummary]
    won_average_amount: Decimal
    new_deals_last_30_days: int


class FunnelStageData(BaseModel):
    stage: DealStage
    total_count: int
    by_status: dict[str, int]
    conversion_rate: float | None = None


class DealsFunnelResponse(BaseModel):
    stages: list[FunnelStageData]
