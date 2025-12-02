from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity import Activity
from app.models.enums import ActivityType
from app.repositories.base import BaseRepository


class ActivityRepository(BaseRepository[Activity]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Activity, session)

    async def get_by_deal(self, deal_id: int, limit: int = 100) -> list[Activity]:
        result = await self.session.execute(
            select(Activity)
            .where(Activity.deal_id == deal_id)
            .order_by(Activity.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def create_activity(
        self,
        deal_id: int,
        activity_type: ActivityType,
        payload: dict[str, Any],
        author_id: int | None = None,
    ) -> Activity:
        activity = Activity(
            deal_id=deal_id,
            type=activity_type,
            payload=payload,
            author_id=author_id,
        )
        self.session.add(activity)
        await self.session.flush()
        await self.session.refresh(activity)
        return activity
