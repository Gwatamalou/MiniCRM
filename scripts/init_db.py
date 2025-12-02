import asyncio
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.security import get_password_hash
from app.models.enums import DealStage, DealStatus, OrganizationRole
from app.repositories.contact import ContactRepository
from app.repositories.deal import DealRepository
from app.repositories.organization import OrganizationRepository
from app.repositories.user import UserRepository


async def init_sample_data() -> None:
    engine = create_async_engine(settings.database_url, echo=True)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        user_repo = UserRepository(session)
        org_repo = OrganizationRepository(session)
        contact_repo = ContactRepository(session)
        deal_repo = DealRepository(session)

        # Create users
        owner = await user_repo.create(
            email="owner@example.com",
            hashed_password=get_password_hash("password123"),
            name="Alice Owner",
        )

        manager = await user_repo.create(
            email="manager@example.com",
            hashed_password=get_password_hash("password123"),
            name="Bob Manager",
        )

        member = await user_repo.create(
            email="member@example.com",
            hashed_password=get_password_hash("password123"),
            name="Charlie Member",
        )

        org = await org_repo.create(name="Acme Corporation")

        await org_repo.add_member(org.id, owner.id, OrganizationRole.OWNER)
        await org_repo.add_member(org.id, manager.id, OrganizationRole.MANAGER)
        await org_repo.add_member(org.id, member.id, OrganizationRole.MEMBER)

        contacts = []
        for i in range(5):
            contact = await contact_repo.create(
                organization_id=org.id,
                owner_id=owner.id,
                name=f"Contact {i+1}",
                email=f"contact{i+1}@example.com",
                phone=f"+123456789{i}",
            )
            contacts.append(contact)

        statuses = [
            DealStatus.NEW,
            DealStatus.IN_PROGRESS,
            DealStatus.WON,
            DealStatus.LOST,
        ]
        stages = [
            DealStage.QUALIFICATION,
            DealStage.PROPOSAL,
            DealStage.NEGOTIATION,
            DealStage.CLOSED,
        ]

        for i, contact in enumerate(contacts):
            for j in range(2):
                await deal_repo.create(
                    organization_id=org.id,
                    contact_id=contact.id,
                    owner_id=owner.id if i % 2 == 0 else manager.id,
                    title=f"Deal {i*2+j+1}: {contact.name}",
                    amount=Decimal(str((i + 1) * 1000 + j * 500)),
                    currency="USD",
                    status=statuses[j % len(statuses)],
                    stage=stages[j % len(stages)],
                )

        await session.commit()

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(init_sample_data())
