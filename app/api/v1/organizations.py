from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_db
from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException
from app.models.user import User
from app.schemas.organization import (
    AddMemberRequest,
    CreateOrganizationRequest,
    OrganizationMemberResponse,
    OrganizationResponse,
)
from app.services.organization import OrganizationService

router = APIRouter()


@router.post(
    "", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED
)
async def create_organization(
    data: CreateOrganizationRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> OrganizationResponse:
    """Создать новую организацию. Текущий пользователь становится владельцем."""
    org_service = OrganizationService(session)
    organization = await org_service.create_organization(current_user.id, data)
    return OrganizationResponse.model_validate(organization)


@router.get("/me", response_model=list[OrganizationMemberResponse])
async def get_my_organizations(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> list[OrganizationMemberResponse]:
    org_service = OrganizationService(session)
    memberships = await org_service.get_user_organizations(current_user.id)
    return [OrganizationMemberResponse.model_validate(m) for m in memberships]


@router.post("/{organization_id}/members", response_model=OrganizationMemberResponse)
async def add_member(
    organization_id: int,
    data: AddMemberRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> OrganizationMemberResponse:
    try:
        org_service = OrganizationService(session)
        member = await org_service.add_member(organization_id, current_user.id, data)
        return OrganizationMemberResponse.model_validate(member)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ConflictException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.message)
