from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException, ValidationException
from app.models.activity import Activity
from app.models.enums import ActivityType
from app.repositories.activity import ActivityRepository
from app.repositories.deal import DealRepository
from app.schemas.activity import ActivityCreate
from app.services.organization import OrganizationService


class ActivityService:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.activity_repo = ActivityRepository(session)
        self.deal_repo = DealRepository(session)
        self.org_service = OrganizationService(session)

    async def get_activities(
        self, deal_id: int, organization_id: int, user_id: int, limit: int = 100
    ) -> list[Activity]:
        await self.org_service.check_access(organization_id, user_id)

        deal = await self.deal_repo.get_by_id(deal_id)
        if not deal or deal.organization_id != organization_id:
            raise NotFoundException("Deal not found")

        return await self.activity_repo.get_by_deal(deal_id, limit)

    async def create_activity(
        self, organization_id: int, user_id: int, data: ActivityCreate
    ) -> Activity:
        await self.org_service.check_access(organization_id, user_id)

        if data.type != ActivityType.COMMENT:
            raise ValidationException(
                "Only comment activities can be created manually. "
                "Other activity types are created automatically by the system."
            )

        deal = await self.deal_repo.get_by_id(data.deal_id)
        if not deal:
            raise NotFoundException("Deal not found")

        if deal.organization_id != organization_id:
            raise ValidationException("Deal must belong to the same organization")

        activity = await self.activity_repo.create_activity(
            deal_id=data.deal_id,
            activity_type=data.type,
            payload=data.payload,
            author_id=user_id,
        )

        await self.session.commit()
        return activity
