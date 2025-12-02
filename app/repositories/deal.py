from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.deal import Deal
from app.models.enums import DealStage, DealStatus
from app.repositories.base import BaseRepository


class DealRepository(BaseRepository[Deal]):

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Deal, session)

    async def get_by_organization(
        self,
        organization_id: int,
        skip: int = 0,
        limit: int = 100,
        status: list[DealStatus] | None = None,
        stage: DealStage | None = None,
        min_amount: Decimal | None = None,
        max_amount: Decimal | None = None,
        owner_id: int | None = None,
        order_by: str = "created_at",
        order: str = "desc",
    ) -> list[Deal]:
        query = select(Deal).where(Deal.organization_id == organization_id)

        if status:
            query = query.where(Deal.status.in_(status))

        if stage:
            query = query.where(Deal.stage == stage)

        if min_amount is not None:
            query = query.where(Deal.amount >= min_amount)

        if max_amount is not None:
            query = query.where(Deal.amount <= max_amount)

        if owner_id is not None:
            query = query.where(Deal.owner_id == owner_id)

        order_column = getattr(Deal, order_by, Deal.created_at)
        if order.lower() == "asc":
            query = query.order_by(order_column.asc())
        else:
            query = query.order_by(order_column.desc())

        query = query.offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_summary_by_status(
        self, organization_id: int
    ) -> list[tuple[DealStatus, int, Decimal]]:
        result = await self.session.execute(
            select(
                Deal.status,
                func.count(Deal.id).label("count"),
                func.coalesce(func.sum(Deal.amount), 0).label("total_amount"),
            )
            .where(Deal.organization_id == organization_id)
            .group_by(Deal.status)
        )
        return list(result.all())

    async def get_won_average_amount(self, organization_id: int) -> Decimal:
        result = await self.session.execute(
            select(func.avg(Deal.amount)).where(
                and_(
                    Deal.organization_id == organization_id,
                    Deal.status == DealStatus.WON,
                )
            )
        )
        avg_amount = result.scalar_one_or_none()
        return Decimal(str(avg_amount)) if avg_amount else Decimal("0.00")

    async def get_new_deals_count(self, organization_id: int, days: int = 30) -> int:
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        result = await self.session.execute(
            select(func.count(Deal.id)).where(
                and_(
                    Deal.organization_id == organization_id,
                    Deal.created_at >= cutoff_date,
                )
            )
        )
        return result.scalar_one() or 0

    async def get_funnel_data(
        self, organization_id: int
    ) -> list[tuple[DealStage, DealStatus, int]]:
        result = await self.session.execute(
            select(
                Deal.stage,
                Deal.status,
                func.count(Deal.id).label("count"),
            )
            .where(Deal.organization_id == organization_id)
            .group_by(Deal.stage, Deal.status)
            .order_by(Deal.stage)
        )
        return list(result.all())
