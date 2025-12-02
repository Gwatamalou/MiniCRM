from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException
from app.models.contact import Contact
from app.models.enums import OrganizationRole
from app.repositories.contact import ContactRepository
from app.schemas.contact import ContactCreate, ContactUpdate
from app.services.organization import OrganizationService


class ContactService:

    def __init__(self, session: AsyncSession) -> None:

        self.session = session
        self.contact_repo = ContactRepository(session)
        self.org_service = OrganizationService(session)

    async def get_contacts(
        self,
        organization_id: int,
        user_id: int,
        skip: int = 0,
        limit: int = 100,
        search: str | None = None,
        owner_id: int | None = None,
    ) -> list[Contact]:
        role = await self.org_service.check_access(organization_id, user_id)

        if (
            role == OrganizationRole.MEMBER
            and owner_id is not None
            and owner_id != user_id
        ):
            raise ForbiddenException("Members can only view their own contacts")

        return await self.contact_repo.get_by_organization(
            organization_id=organization_id,
            skip=skip,
            limit=limit,
            search=search,
            owner_id=owner_id,
        )

    async def get_contact(
        self, contact_id: int, organization_id: int, user_id: int
    ) -> Contact:

        await self.org_service.check_access(organization_id, user_id)

        contact = await self.contact_repo.get_by_id(contact_id)
        if not contact or contact.organization_id != organization_id:
            raise NotFoundException("Contact not found")

        return contact

    async def create_contact(
        self, organization_id: int, user_id: int, data: ContactCreate
    ) -> Contact:

        await self.org_service.check_access(organization_id, user_id)

        contact = await self.contact_repo.create(
            organization_id=organization_id,
            owner_id=user_id,
            name=data.name,
            email=data.email,
            phone=data.phone,
        )

        await self.session.commit()
        return contact

    async def update_contact(
        self,
        contact_id: int,
        organization_id: int,
        user_id: int,
        data: ContactUpdate,
    ) -> Contact:

        contact = await self.get_contact(contact_id, organization_id, user_id)

        role = await self.org_service.get_user_role(organization_id, user_id)
        if role and not self.org_service.can_modify_resource(
            role, contact.owner_id, user_id
        ):
            raise ForbiddenException("You don't have permission to modify this contact")

        update_data = data.model_dump(exclude_unset=True)
        contact = await self.contact_repo.update(contact, **update_data)

        await self.session.commit()
        return contact

    async def delete_contact(
        self, contact_id: int, organization_id: int, user_id: int
    ) -> None:

        contact = await self.get_contact(contact_id, organization_id, user_id)

        role = await self.org_service.get_user_role(organization_id, user_id)
        if role and not self.org_service.can_modify_resource(
            role, contact.owner_id, user_id
        ):
            raise ForbiddenException("You don't have permission to delete this contact")

        if await self.contact_repo.has_active_deals(contact_id):
            raise ConflictException("Cannot delete contact with active deals")

        await self.contact_repo.delete(contact)
        await self.session.commit()
