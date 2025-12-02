from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contact import Contact
from app.repositories.base import BaseRepository


class ContactRepository(BaseRepository[Contact]):

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Contact, session)

    async def get_by_organization(
        self,
        organization_id: int,
        skip: int = 0,
        limit: int = 100,
        search: str | None = None,
        owner_id: int | None = None,
    ) -> list[Contact]:
        query = select(Contact).where(Contact.organization_id == organization_id)

        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                or_(
                    Contact.name.ilike(search_pattern),
                    Contact.email.ilike(search_pattern),
                )
            )

        if owner_id is not None:
            query = query.where(Contact.owner_id == owner_id)

        query = query.offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def has_active_deals(self, contact_id: int) -> bool:
        from app.models.deal import Deal

        result = await self.session.execute(
            select(Deal).where(Deal.contact_id == contact_id).limit(1)
        )
        return result.scalar_one_or_none() is not None
