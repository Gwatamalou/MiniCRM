from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache
from app.core.config import settings
from app.models.enums import DealStage
from app.repositories.deal import DealRepository
from app.schemas.analytics import (
    DealsFunnelResponse,
    DealsSummaryResponse,
    DealStatusSummary,
    FunnelStageData,
)
from app.services.organization import OrganizationService


class AnalyticsService:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.deal_repo = DealRepository(session)
        self.org_service = OrganizationService(session)

    async def get_deals_summary(
        self, organization_id: int, user_id: int
    ) -> DealsSummaryResponse:
        await self.org_service.check_access(organization_id, user_id)

        cache_key = f"deals_summary:{organization_id}"
        cached_data = await cache.get(cache_key)
        if cached_data:
            return DealsSummaryResponse(**cached_data)

        status_data = await self.deal_repo.get_summary_by_status(organization_id)

        by_status = [
            DealStatusSummary(
                status=status,
                count=count,
                total_amount=Decimal(str(total_amount)),
            )
            for status, count, total_amount in status_data
        ]

        won_average = await self.deal_repo.get_won_average_amount(organization_id)

        new_deals_count = await self.deal_repo.get_new_deals_count(
            organization_id, days=30
        )

        result = DealsSummaryResponse(
            by_status=by_status,
            won_average_amount=won_average,
            new_deals_last_30_days=new_deals_count,
        )

        await cache.set(cache_key, result, ttl=settings.CACHE_TTL_SECONDS)

        return result

    async def get_deals_funnel(
        self, organization_id: int, user_id: int
    ) -> DealsFunnelResponse:
        await self.org_service.check_access(organization_id, user_id)

        cache_key = f"deals_funnel:{organization_id}"
        cached_data = await cache.get(cache_key)
        if cached_data:
            return DealsFunnelResponse(**cached_data)

        funnel_data = await self.deal_repo.get_funnel_data(organization_id)

        stage_map: dict[DealStage, dict[str, int]] = {}
        stage_totals: dict[DealStage, int] = {}

        for stage, status, count in funnel_data:
            if stage not in stage_map:
                stage_map[stage] = {}
                stage_totals[stage] = 0

            stage_map[stage][status.value] = count
            stage_totals[stage] += count

        stages_list: list[FunnelStageData] = []
        stage_order = [
            DealStage.QUALIFICATION,
            DealStage.PROPOSAL,
            DealStage.NEGOTIATION,
            DealStage.CLOSED,
        ]

        previous_total = 0
        for stage in stage_order:
            total_count = stage_totals.get(stage, 0)
            by_status = stage_map.get(stage, {})

            conversion_rate = None
            if previous_total > 0:
                conversion_rate = (total_count / previous_total) * 100

            stages_list.append(
                FunnelStageData(
                    stage=stage,
                    total_count=total_count,
                    by_status=by_status,
                    conversion_rate=conversion_rate,
                )
            )

            previous_total = total_count

        result = DealsFunnelResponse(stages=stages_list)

        await cache.set(cache_key, result, ttl=settings.CACHE_TTL_SECONDS)

        return result
