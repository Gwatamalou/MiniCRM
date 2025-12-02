from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import OrganizationRole
from app.models.organization import Organization, OrganizationMember
from app.repositories.base import BaseRepository


class OrganizationRepository(BaseRepository[Organization]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Organization, session)

    async def get_user_organizations(self, user_id: int) -> list[OrganizationMember]:
        result = await self.session.execute(
            select(OrganizationMember)
            .where(OrganizationMember.user_id == user_id)
            .options(selectinload(OrganizationMember.organization))
        )
        return list(result.scalars().all())

    async def get_membership(
        self, organization_id: int, user_id: int
    ) -> OrganizationMember | None:
        result = await self.session.execute(
            select(OrganizationMember).where(
                OrganizationMember.organization_id == organization_id,
                OrganizationMember.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def add_member(
        self, organization_id: int, user_id: int, role: OrganizationRole
    ) -> OrganizationMember:
        member = OrganizationMember(
            organization_id=organization_id, user_id=user_id, role=role
        )
        self.session.add(member)
        await self.session.flush()
        await self.session.refresh(member, ["organization"])
        return member

    async def is_member(self, organization_id: int, user_id: int) -> bool:
        membership = await self.get_membership(organization_id, user_id)
        return membership is not None
