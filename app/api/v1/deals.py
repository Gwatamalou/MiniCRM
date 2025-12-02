from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_db, get_organization_id
from app.core.exceptions import ForbiddenException, NotFoundException, ValidationException
from app.models.enums import DealStage, DealStatus
from app.models.user import User
from app.schemas.deal import DealCreate, DealResponse, DealUpdate
from app.services.deal import DealService

router = APIRouter()


@router.get("", response_model=list[DealResponse])
async def get_deals(
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    status: list[DealStatus] | None = Query(None),
    stage: DealStage | None = None,
    min_amount: Decimal | None = None,
    max_amount: Decimal | None = None,
    owner_id: int | None = None,
    order_by: str = Query("created_at"),
    order: str = Query("desc", regex="^(asc|desc)$"),
) -> list[DealResponse]:
    try:
        deal_service = DealService(session)
        skip = (page - 1) * page_size
        deals = await deal_service.get_deals(
            organization_id=organization_id,
            user_id=current_user.id,
            skip=skip,
            limit=page_size,
            status=status,
            stage=stage,
            min_amount=min_amount,
            max_amount=max_amount,
            owner_id=owner_id,
            order_by=order_by,
            order=order,
        )
        return [DealResponse.model_validate(d) for d in deals]
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)


@router.get("/{deal_id}", response_model=DealResponse)
async def get_deal(
    deal_id: int,
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> DealResponse:
    try:
        deal_service = DealService(session)
        deal = await deal_service.get_deal(deal_id, organization_id, current_user.id)
        return DealResponse.model_validate(deal)
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)


@router.post("", response_model=DealResponse, status_code=status.HTTP_201_CREATED)
async def create_deal(
    data: DealCreate,
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> DealResponse:
    try:
        deal_service = DealService(session)
        deal = await deal_service.create_deal(organization_id, current_user.id, data)
        return DealResponse.model_validate(deal)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ValidationException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)


@router.patch("/{deal_id}", response_model=DealResponse)
async def update_deal(
    deal_id: int,
    data: DealUpdate,
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> DealResponse:
    try:
        deal_service = DealService(session)
        deal = await deal_service.update_deal(
            deal_id, organization_id, current_user.id, data
        )
        return DealResponse.model_validate(deal)
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)
    except ValidationException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)


@router.delete("/{deal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_deal(
    deal_id: int,
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    try:
        deal_service = DealService(session)
        await deal_service.delete_deal(deal_id, organization_id, current_user.id)
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)
