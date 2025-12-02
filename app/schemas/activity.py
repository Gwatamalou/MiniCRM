from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.models.enums import ActivityType


class ActivityBase(BaseModel):
    type: ActivityType
    payload: dict[str, Any]


class ActivityCreate(ActivityBase):
    deal_id: int


class ActivityResponse(ActivityBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    deal_id: int
    author_id: int | None
    created_at: datetime
