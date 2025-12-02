"""Unit tests for service layer business logic."""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenException, ValidationException
from app.models.enums import DealStage, DealStatus, OrganizationRole
from app.repositories.contact import ContactRepository
from app.repositories.deal import DealRepository
from app.repositories.organization import OrganizationRepository
from app.repositories.user import UserRepository
from app.schemas.deal import DealUpdate
from app.schemas.task import TaskCreate
from app.services.contact import ContactService
from app.services.deal import DealService
from app.services.organization import OrganizationService
from app.services.task import TaskService


@pytest.mark.asyncio
async def test_deal_cannot_be_won_with_zero_amount(test_session: AsyncSession) -> None:
    """Test that deal cannot be marked as won with amount <= 0."""
    # Setup
    user_repo = UserRepository(test_session)
    org_repo = OrganizationRepository(test_session)
    contact_repo = ContactRepository(test_session)
    deal_repo = DealRepository(test_session)

    user = await user_repo.create(
        email="user@test.com", hashed_password="hash", name="User"
    )
    org = await org_repo.create(name="Test Org")
    await org_repo.add_member(org.id, user.id, OrganizationRole.OWNER)

    contact = await contact_repo.create(
        organization_id=org.id,
        owner_id=user.id,
        name="Contact",
        email="contact@test.com",
    )

    deal = await deal_repo.create(
        organization_id=org.id,
        contact_id=contact.id,
        owner_id=user.id,
        title="Test Deal",
        amount=Decimal("0.00"),
        currency="USD",
    )
    await test_session.commit()

    # Test
    deal_service = DealService(test_session)
    update_data = DealUpdate(status=DealStatus.WON)

    with pytest.raises(ValidationException) as exc_info:
        await deal_service.update_deal(deal.id, org.id, user.id, update_data)

    assert "amount <= 0" in str(exc_info.value.message).lower()


@pytest.mark.asyncio
async def test_member_cannot_move_stage_backwards(test_session: AsyncSession) -> None:
    """Test that members cannot move deal stage backwards."""
    # Setup
    user_repo = UserRepository(test_session)
    org_repo = OrganizationRepository(test_session)
    contact_repo = ContactRepository(test_session)
    deal_repo = DealRepository(test_session)

    user = await user_repo.create(
        email="member@test.com", hashed_password="hash", name="Member"
    )
    org = await org_repo.create(name="Test Org")
    await org_repo.add_member(org.id, user.id, OrganizationRole.MEMBER)

    contact = await contact_repo.create(
        organization_id=org.id,
        owner_id=user.id,
        name="Contact",
        email="contact@test.com",
    )

    deal = await deal_repo.create(
        organization_id=org.id,
        contact_id=contact.id,
        owner_id=user.id,
        title="Test Deal",
        amount=Decimal("1000.00"),
        currency="USD",
        stage=DealStage.NEGOTIATION,
    )
    await test_session.commit()

    # Test
    deal_service = DealService(test_session)
    update_data = DealUpdate(stage=DealStage.PROPOSAL)

    with pytest.raises(ValidationException) as exc_info:
        await deal_service.update_deal(deal.id, org.id, user.id, update_data)

    assert "backwards" in str(exc_info.value.message).lower()


@pytest.mark.asyncio
async def test_admin_can_move_stage_backwards(test_session: AsyncSession) -> None:
    """Test that admins can move deal stage backwards."""
    # Setup
    user_repo = UserRepository(test_session)
    org_repo = OrganizationRepository(test_session)
    contact_repo = ContactRepository(test_session)
    deal_repo = DealRepository(test_session)

    user = await user_repo.create(
        email="admin@test.com", hashed_password="hash", name="Admin"
    )
    org = await org_repo.create(name="Test Org")
    await org_repo.add_member(org.id, user.id, OrganizationRole.ADMIN)

    contact = await contact_repo.create(
        organization_id=org.id,
        owner_id=user.id,
        name="Contact",
        email="contact@test.com",
    )

    deal = await deal_repo.create(
        organization_id=org.id,
        contact_id=contact.id,
        owner_id=user.id,
        title="Test Deal",
        amount=Decimal("1000.00"),
        currency="USD",
        stage=DealStage.NEGOTIATION,
    )
    await test_session.commit()

    # Test
    deal_service = DealService(test_session)
    update_data = DealUpdate(stage=DealStage.PROPOSAL)

    # Should not raise exception
    updated_deal = await deal_service.update_deal(deal.id, org.id, user.id, update_data)
    assert updated_deal.stage == DealStage.PROPOSAL


@pytest.mark.asyncio
async def test_task_due_date_cannot_be_in_past(test_session: AsyncSession) -> None:
    """Test that task due_date cannot be in the past."""
    # Setup
    user_repo = UserRepository(test_session)
    org_repo = OrganizationRepository(test_session)
    contact_repo = ContactRepository(test_session)
    deal_repo = DealRepository(test_session)

    user = await user_repo.create(
        email="user@test.com", hashed_password="hash", name="User"
    )
    org = await org_repo.create(name="Test Org")
    await org_repo.add_member(org.id, user.id, OrganizationRole.OWNER)

    contact = await contact_repo.create(
        organization_id=org.id,
        owner_id=user.id,
        name="Contact",
        email="contact@test.com",
    )

    deal = await deal_repo.create(
        organization_id=org.id,
        contact_id=contact.id,
        owner_id=user.id,
        title="Test Deal",
        amount=Decimal("1000.00"),
        currency="USD",
    )
    await test_session.commit()

    # Test
    task_service = TaskService(test_session)
    yesterday = date.today() - timedelta(days=1)
    task_data = TaskCreate(deal_id=deal.id, title="Test Task", due_date=yesterday)

    with pytest.raises(ValidationException) as exc_info:
        await task_service.create_task(org.id, user.id, task_data)

    assert "past" in str(exc_info.value.message).lower()


@pytest.mark.asyncio
async def test_member_can_only_modify_own_resources(test_session: AsyncSession) -> None:
    """Test that members can only modify their own resources."""
    # Setup
    user_repo = UserRepository(test_session)
    org_repo = OrganizationRepository(test_session)
    contact_repo = ContactRepository(test_session)

    owner = await user_repo.create(
        email="owner@test.com", hashed_password="hash", name="Owner"
    )
    member = await user_repo.create(
        email="member@test.com", hashed_password="hash", name="Member"
    )
    org = await org_repo.create(name="Test Org")
    await org_repo.add_member(org.id, owner.id, OrganizationRole.OWNER)
    await org_repo.add_member(org.id, member.id, OrganizationRole.MEMBER)

    # Owner creates a contact
    contact = await contact_repo.create(
        organization_id=org.id,
        owner_id=owner.id,
        name="Contact",
        email="contact@test.com",
    )
    await test_session.commit()

    # Test - member tries to delete owner's contact
    contact_service = ContactService(test_session)

    with pytest.raises(ForbiddenException):
        await contact_service.delete_contact(contact.id, org.id, member.id)


@pytest.mark.asyncio
async def test_organization_role_permissions(test_session: AsyncSession) -> None:
    """Test organization role permission checks."""
    org_service = OrganizationService(test_session)

    # Test owner/admin can modify any resource
    assert org_service.can_modify_resource(OrganizationRole.OWNER, 1, 2) is True
    assert org_service.can_modify_resource(OrganizationRole.ADMIN, 1, 2) is True
    assert org_service.can_modify_resource(OrganizationRole.MANAGER, 1, 2) is True

    # Test member can only modify own resources
    assert org_service.can_modify_resource(OrganizationRole.MEMBER, 1, 1) is True
    assert org_service.can_modify_resource(OrganizationRole.MEMBER, 1, 2) is False
