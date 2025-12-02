from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import OrganizationRole


class OrganizationBase(BaseModel):
    name: str


class CreateOrganizationRequest(BaseModel):
    name: str


class OrganizationResponse(OrganizationBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class OrganizationMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    user_id: int
    role: OrganizationRole
    organization: OrganizationResponse


class AddMemberRequest(BaseModel):
    user_email: str
    role: OrganizationRole = OrganizationRole.MEMBER
