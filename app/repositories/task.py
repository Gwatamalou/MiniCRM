from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
from app.repositories.base import BaseRepository


class TaskRepository(BaseRepository[Task]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Task, session)

    async def get_by_deal(
        self,
        deal_id: int,
        only_open: bool = False,
        due_before: date | None = None,
        due_after: date | None = None,
    ) -> list[Task]:
        query = select(Task).where(Task.deal_id == deal_id)

        if only_open:
            query = query.where(~Task.is_done)

        if due_before:
            query = query.where(Task.due_date <= due_before)

        if due_after:
            query = query.where(Task.due_date >= due_after)

        query = query.order_by(Task.due_date.asc())
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_by_organization(
        self,
        organization_id: int,
        deal_id: int | None = None,
        only_open: bool = False,
        due_before: date | None = None,
        due_after: date | None = None,
    ) -> list[Task]:
        from app.models.deal import Deal

        query = (
            select(Task)
            .join(Deal, Task.deal_id == Deal.id)
            .where(Deal.organization_id == organization_id)
        )

        if deal_id:
            query = query.where(Task.deal_id == deal_id)

        if only_open:
            query = query.where(~Task.is_done)

        if due_before:
            query = query.where(Task.due_date <= due_before)

        if due_after:
            query = query.where(Task.due_date >= due_after)

        query = query.order_by(Task.due_date.asc())
        result = await self.session.execute(query)
        return list(result.scalars().all())
