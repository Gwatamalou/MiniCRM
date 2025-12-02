from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_db, get_organization_id
from app.core.exceptions import ForbiddenException
from app.models.user import User
from app.schemas.analytics import DealsFunnelResponse, DealsSummaryResponse
from app.services.analytics import AnalyticsService

router = APIRouter()


@router.get("/deals/summary", response_model=DealsSummaryResponse)
async def get_deals_summary(
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> DealsSummaryResponse:
    try:
        analytics_service = AnalyticsService(session)
        return await analytics_service.get_deals_summary(
            organization_id, current_user.id
        )
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)


@router.get("/deals/funnel", response_model=DealsFunnelResponse)
async def get_deals_funnel(
    organization_id: Annotated[int, Depends(get_organization_id)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> DealsFunnelResponse:
    try:
        analytics_service = AnalyticsService(session)
        return await analytics_service.get_deals_funnel(
            organization_id, current_user.id
        )
    except ForbiddenException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=e.message)
