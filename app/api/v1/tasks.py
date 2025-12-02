from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_db, get_organization_id
from app.core.exceptions import ForbiddenException, NotFoundException, ValidationException
from app.models.user import User
from app.schemas.task import TaskCreate, TaskResponse, TaskUpdate
from app.services.task import TaskService

router = APIRouter()


@router.get("", response_model=list[TaskResponse])
async def get_tasks(
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
    deal_id: int | None = None,
    only_open: bool = False,
    due_before: date | None = None,
    due_after: date | None = None,
) -> list[TaskResponse]:
    try:
        task_service = TaskService(session)
        tasks = await task_service.get_tasks(
            organization_id=organization_id,
            user_id=current_user.id,
            deal_id=deal_id,
            only_open=only_open,
            due_before=due_before,
            due_after=due_after,
        )
        return [TaskResponse.model_validate(t) for t in tasks]
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TaskResponse:
    try:
        task_service = TaskService(session)
        task = await task_service.get_task(task_id, organization_id, current_user.id)
        return TaskResponse.model_validate(task)
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    data: TaskCreate,
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TaskResponse:
    try:
        task_service = TaskService(session)
        task = await task_service.create_task(organization_id, current_user.id, data)
        return TaskResponse.model_validate(task)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ValidationException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    data: TaskUpdate,
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TaskResponse:
    try:
        task_service = TaskService(session)
        task = await task_service.update_task(
            task_id, organization_id, current_user.id, data
        )
        return TaskResponse.model_validate(task)
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)
    except ValidationException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    try:
        task_service = TaskService(session)
        await task_service.delete_task(task_id, organization_id, current_user.id)
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)
