from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenException, NotFoundException, ValidationException
from app.models.enums import ActivityType, OrganizationRole
from app.models.task import Task
from app.repositories.activity import ActivityRepository
from app.repositories.deal import DealRepository
from app.repositories.task import TaskRepository
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.organization import OrganizationService


class TaskService:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.task_repo = TaskRepository(session)
        self.deal_repo = DealRepository(session)
        self.activity_repo = ActivityRepository(session)
        self.org_service = OrganizationService(session)

    async def get_tasks(
        self,
        organization_id: int,
        user_id: int,
        deal_id: int | None = None,
        only_open: bool = False,
        due_before: date | None = None,
        due_after: date | None = None,
    ) -> list[Task]:

        await self.org_service.check_access(organization_id, user_id)

        return await self.task_repo.get_by_organization(
            organization_id=organization_id,
            deal_id=deal_id,
            only_open=only_open,
            due_before=due_before,
            due_after=due_after,
        )

    async def get_task(self, task_id: int, organization_id: int, user_id: int) -> Task:
        await self.org_service.check_access(organization_id, user_id)

        task = await self.task_repo.get_by_id(task_id)
        if not task:
            raise NotFoundException("Task not found")

        deal = await self.deal_repo.get_by_id(task.deal_id)
        if not deal or deal.organization_id != organization_id:
            raise NotFoundException("Task not found")

        return task

    async def create_task(
        self, organization_id: int, user_id: int, data: TaskCreate
    ) -> Task:
        role = await self.org_service.check_access(organization_id, user_id)

        deal = await self.deal_repo.get_by_id(data.deal_id)
        if not deal:
            raise NotFoundException("Deal not found")

        if deal.organization_id != organization_id:
            raise ValidationException("Deal must belong to the same organization")

        if role == OrganizationRole.MEMBER and deal.owner_id != user_id:
            raise ForbiddenException(
                "Members can only create tasks for their own deals"
            )

        if data.due_date < date.today():
            raise ValidationException("Due date cannot be in the past")

        task = await self.task_repo.create(
            deal_id=data.deal_id,
            title=data.title,
            description=data.description,
            due_date=data.due_date,
        )

        await self.activity_repo.create_activity(
            deal_id=deal.id,
            activity_type=ActivityType.TASK_CREATED,
            payload={
                "task_id": task.id,
                "task_title": task.title,
                "due_date": task.due_date.isoformat(),
            },
            author_id=user_id,
        )

        await self.session.commit()
        return task

    async def update_task(
        self,
        task_id: int,
        organization_id: int,
        user_id: int,
        data: TaskUpdate,
    ) -> Task:

        task = await self.get_task(task_id, organization_id, user_id)

        deal = await self.deal_repo.get_by_id(task.deal_id)
        if not deal:
            raise NotFoundException("Associated deal not found")

        role = await self.org_service.get_user_role(organization_id, user_id)
        if role and not self.org_service.can_modify_resource(
            role, deal.owner_id, user_id
        ):
            raise ForbiddenException("You don't have permission to modify this task")

        update_data = data.model_dump(exclude_unset=True)

        if "due_date" in update_data and update_data["due_date"] < date.today():
            raise ValidationException("Due date cannot be in the past")

        task = await self.task_repo.update(task, **update_data)

        await self.session.commit()
        return task

    async def delete_task(
        self, task_id: int, organization_id: int, user_id: int
    ) -> None:

        task = await self.get_task(task_id, organization_id, user_id)

        deal = await self.deal_repo.get_by_id(task.deal_id)
        if not deal:
            raise NotFoundException("Associated deal not found")

        role = await self.org_service.get_user_role(organization_id, user_id)
        if role and not self.org_service.can_modify_resource(
            role, deal.owner_id, user_id
        ):
            raise ForbiddenException("You don't have permission to delete this task")

        await self.task_repo.delete(task)
        await self.session.commit()
