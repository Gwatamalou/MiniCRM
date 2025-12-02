from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenException, NotFoundException, ValidationException
from app.models.deal import Deal
from app.models.enums import ActivityType, DealStage, DealStatus, OrganizationRole
from app.repositories.activity import ActivityRepository
from app.repositories.contact import ContactRepository
from app.repositories.deal import DealRepository
from app.schemas.deal import DealCreate, DealUpdate
from app.services.organization import OrganizationService


class DealService:
    STAGE_ORDER = [
        DealStage.QUALIFICATION,
        DealStage.PROPOSAL,
        DealStage.NEGOTIATION,
        DealStage.CLOSED,
    ]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.deal_repo = DealRepository(session)
        self.contact_repo = ContactRepository(session)
        self.activity_repo = ActivityRepository(session)
        self.org_service = OrganizationService(session)

    async def get_deals(
        self,
        organization_id: int,
        user_id: int,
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

        role = await self.org_service.check_access(organization_id, user_id)

        if (
            role == OrganizationRole.MEMBER
            and owner_id is not None
            and owner_id != user_id
        ):
            raise ForbiddenException("Members can only view their own deals")

        return await self.deal_repo.get_by_organization(
            organization_id=organization_id,
            skip=skip,
            limit=limit,
            status=status,
            stage=stage,
            min_amount=min_amount,
            max_amount=max_amount,
            owner_id=owner_id,
            order_by=order_by,
            order=order,
        )

    async def get_deal(self, deal_id: int, organization_id: int, user_id: int) -> Deal:

        await self.org_service.check_access(organization_id, user_id)

        deal = await self.deal_repo.get_by_id(deal_id)
        if not deal or deal.organization_id != organization_id:
            raise NotFoundException("Deal not found")

        return deal

    async def create_deal(
        self, organization_id: int, user_id: int, data: DealCreate
    ) -> Deal:

        await self.org_service.check_access(organization_id, user_id)

        contact = await self.contact_repo.get_by_id(data.contact_id)
        if not contact:
            raise NotFoundException("Contact not found")

        if contact.organization_id != organization_id:
            raise ValidationException(
                "Contact must belong to the same organization as the deal"
            )

        deal = await self.deal_repo.create(
            organization_id=organization_id,
            contact_id=data.contact_id,
            owner_id=user_id,
            title=data.title,
            amount=data.amount,
            currency=data.currency,
            status=data.status,
            stage=data.stage,
        )

        await self.activity_repo.create_activity(
            deal_id=deal.id,
            activity_type=ActivityType.SYSTEM,
            payload={"message": "Deal created"},
            author_id=user_id,
        )

        await self.session.commit()
        return deal

    async def update_deal(
        self,
        deal_id: int,
        organization_id: int,
        user_id: int,
        data: DealUpdate,
    ) -> Deal:

        deal = await self.get_deal(deal_id, organization_id, user_id)

        role = await self.org_service.get_user_role(organization_id, user_id)
        if role and not self.org_service.can_modify_resource(
            role, deal.owner_id, user_id
        ):
            raise ForbiddenException("You don't have permission to modify this deal")

        update_data = data.model_dump(exclude_unset=True)

        new_status = update_data.get("status", deal.status)
        new_amount = update_data.get("amount", deal.amount)

        if new_status == DealStatus.WON and new_amount <= 0:
            raise ValidationException("Cannot mark deal as won with amount <= 0")

        if "stage" in update_data:
            new_stage = update_data["stage"]
            await self._validate_stage_transition(deal.stage, new_stage, role)

            if new_stage != deal.stage:
                await self.activity_repo.create_activity(
                    deal_id=deal.id,
                    activity_type=ActivityType.STAGE_CHANGED,
                    payload={
                        "old_stage": deal.stage.value,
                        "new_stage": new_stage.value,
                    },
                    author_id=user_id,
                )

        if "status" in update_data and update_data["status"] != deal.status:
            await self.activity_repo.create_activity(
                deal_id=deal.id,
                activity_type=ActivityType.STATUS_CHANGED,
                payload={
                    "old_status": deal.status.value,
                    "new_status": update_data["status"].value,
                },
                author_id=user_id,
            )

        deal = await self.deal_repo.update(deal, **update_data)

        await self.session.commit()
        return deal

    async def _validate_stage_transition(
        self,
        current_stage: DealStage,
        new_stage: DealStage,
        role: OrganizationRole | None,
    ) -> None:
        if current_stage == new_stage:
            return

        current_index = self.STAGE_ORDER.index(current_stage)
        new_index = self.STAGE_ORDER.index(new_stage)

        if new_index < current_index:
            if role not in [OrganizationRole.OWNER, OrganizationRole.ADMIN]:
                raise ValidationException(
                    "Only owners and admins can move deal stage backwards"
                )

    async def delete_deal(
        self, deal_id: int, organization_id: int, user_id: int
    ) -> None:
        deal = await self.get_deal(deal_id, organization_id, user_id)

        role = await self.org_service.get_user_role(organization_id, user_id)
        if role and not self.org_service.can_modify_resource(
            role, deal.owner_id, user_id
        ):
            raise ForbiddenException("You don't have permission to delete this deal")

        await self.deal_repo.delete(deal)
        await self.session.commit()
