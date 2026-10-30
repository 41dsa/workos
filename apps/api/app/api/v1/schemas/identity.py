from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class PermissionOut(BaseModel):
    id: UUID
    resource: str
    action: str
    scope: dict | None = None


class RoleOut(BaseModel):
    id: UUID
    name: str
    code: str
    description: str | None = None
    permissions: list[PermissionOut] = []


class UserOut(BaseModel):
    id: UUID
    username: str
    display_name: str
    email: str | None = None
    avatar_url: str | None = None
    status: str
    organization_id: UUID | None = None
    department_id: UUID | None = None
    roles: list[RoleOut] = []
    created_at: datetime | None = None
    updated_at: datetime | None = None


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class OrganizationOut(BaseModel):
    id: UUID
    name: str
    code: str | None = None
    parent_id: UUID | None = None
    status: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


class DepartmentOut(BaseModel):
    id: UUID
    organization_id: UUID
    name: str
    code: str
    parent_id: UUID | None = None
    status: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


class PermissionCheckRequest(BaseModel):
    resource: str
    action: str


class PermissionCheckResponse(BaseModel):
    allowed: bool
    resource: str
    action: str
