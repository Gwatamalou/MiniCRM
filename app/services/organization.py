from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException
from app.models.enums import OrganizationRole
from app.models.organization import Organization, OrganizationMember
from app.repositories.organization import OrganizationRepository
from app.repositories.user import UserRepository
from app.schemas.organization import AddMemberRequest, CreateOrganizationRequest


class OrganizationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.org_repo = OrganizationRepository(session)
        self.user_repo = UserRepository(session)

    async def create_organization(
        self, user_id: int, data: CreateOrganizationRequest
    ) -> Organization:
        """Создать новую организацию и добавить текущего пользователя как владельца"""
        organization = await self.org_repo.create(name=data.name)

        await self.org_repo.add_member(
            organization_id=organization.id,
            user_id=user_id,
            role=OrganizationRole.OWNER,
        )

        await self.session.commit()
        return organization

    async def get_user_organizations(self, user_id: int) -> list[OrganizationMember]:
        return await self.org_repo.get_user_organizations(user_id)

    async def get_user_role(
        self, organization_id: int, user_id: int
    ) -> OrganizationRole | None:
        membership = await self.org_repo.get_membership(organization_id, user_id)
        return membership.role if membership else None

    async def check_access(
        self, organization_id: int, user_id: int
    ) -> OrganizationRole:
        role = await self.get_user_role(organization_id, user_id)
        if role is None:
            raise ForbiddenException("Access denied to this organization")
        return role

    async def add_member(
        self,
        organization_id: int,
        current_user_id: int,
        data: AddMemberRequest,
    ) -> OrganizationMember:
        current_role = await self.check_access(organization_id, current_user_id)
        if current_role not in [OrganizationRole.OWNER, OrganizationRole.ADMIN]:
            raise ForbiddenException("Only owners and admins can add members")

        user = await self.user_repo.get_by_email(data.user_email)
        if not user:
            raise NotFoundException("User not found")

        if await self.org_repo.is_member(organization_id, user.id):
            raise ConflictException("User is already a member of this organization")

        member = await self.org_repo.add_member(
            organization_id=organization_id,
            user_id=user.id,
            role=data.role,
        )

        await self.session.commit()
        return member

    def has_permission(
        self,
        role: OrganizationRole,
        required_roles: list[OrganizationRole],
    ) -> bool:
        return role in required_roles

    def can_modify_resource(
        self,
        role: OrganizationRole,
        resource_owner_id: int,
        current_user_id: int,
    ) -> bool:

        if role in [
            OrganizationRole.OWNER,
            OrganizationRole.ADMIN,
            OrganizationRole.MANAGER,
        ]:
            return True

        return resource_owner_id == current_user_id
