from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_db, get_organization_id
from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException
from app.models.user import User
from app.schemas.contact import ContactCreate, ContactResponse, ContactUpdate
from app.services.contact import ContactService

router = APIRouter()


@router.get("", response_model=list[ContactResponse])
async def get_contacts(
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: str | None = None,
    owner_id: int | None = None,
) -> list[ContactResponse]:
    try:
        contact_service = ContactService(session)
        skip = (page - 1) * page_size
        contacts = await contact_service.get_contacts(
            organization_id=organization_id,
            user_id=current_user.id,
            skip=skip,
            limit=page_size,
            search=search,
            owner_id=owner_id,
        )
        return [ContactResponse.model_validate(c) for c in contacts]
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)


@router.get("/{contact_id}", response_model=ContactResponse)
async def get_contact(
    contact_id: int,
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ContactResponse:
    try:
        contact_service = ContactService(session)
        contact = await contact_service.get_contact(
            contact_id, organization_id, current_user.id
        )
        return ContactResponse.model_validate(contact)
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)


@router.post("", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
async def create_contact(
    data: ContactCreate,
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ContactResponse:
    try:
        contact_service = ContactService(session)
        contact = await contact_service.create_contact(
            organization_id, current_user.id, data
        )
        return ContactResponse.model_validate(contact)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)


@router.patch("/{contact_id}", response_model=ContactResponse)
async def update_contact(
    contact_id: int,
    data: ContactUpdate,
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ContactResponse:
    try:
        contact_service = ContactService(session)
        contact = await contact_service.update_contact(
            contact_id, organization_id, current_user.id, data
        )
        return ContactResponse.model_validate(contact)
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contact(
    contact_id: int,
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    try:
        contact_service = ContactService(session)
        await contact_service.delete_contact(
            contact_id, organization_id, current_user.id
        )
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)
    except ConflictException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.message)
