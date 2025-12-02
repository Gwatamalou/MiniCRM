from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_db, get_organization_id
from app.core.exceptions import ForbiddenException, NotFoundException, ValidationException
from app.models.user import User
from app.schemas.activity import ActivityCreate, ActivityResponse
from app.services.activity import ActivityService

router = APIRouter()


@router.get("/{deal_id}/activities", response_model=list[ActivityResponse])
async def get_activities(
    deal_id: int,
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(100, ge=1, le=500),
) -> list[ActivityResponse]:
    try:
        activity_service = ActivityService(session)
        activities = await activity_service.get_activities(
            deal_id=deal_id,
            organization_id=organization_id,
            user_id=current_user.id,
            limit=limit,
        )
        return [ActivityResponse.model_validate(a) for a in activities]
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)


@router.post(
    "/{deal_id}/activities",
    response_model=ActivityResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_activity(
    deal_id: int,
    data: ActivityCreate,
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ActivityResponse:
    data.deal_id = deal_id

    try:
        activity_service = ActivityService(session)
        activity = await activity_service.create_activity(
            organization_id, current_user.id, data
        )
        return ActivityResponse.model_validate(activity)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ValidationException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)
