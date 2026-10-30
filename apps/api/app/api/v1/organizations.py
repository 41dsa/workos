from uuid import UUID

from fastapi import APIRouter, Request

from apps.api.app.api.v1.schemas.identity import DepartmentOut, OrganizationOut
from apps.api.app.application.organization_service import OrganizationService
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc

router = APIRouter(tags=["organization"])


@router.get("/organizations")
def list_organizations(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "organization", "read")
    service = OrganizationService(session)
    organizations = [
        OrganizationOut.model_validate(org, from_attributes=True).model_dump(mode="json")
        for org in service.list_organizations()
    ]
    return success_response(
        organizations,
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/organizations/{organization_id}")
def get_organization(
    organization_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "organization", "read")
    service = OrganizationService(session)
    organization = service.get_organization(organization_id)
    data = OrganizationOut.model_validate(organization, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/departments")
def list_departments(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
    organization_id: UUID | None = None,
) -> dict:
    identity_service.require_permission(current_user, "organization", "read")
    service = OrganizationService(session)
    departments = [
        DepartmentOut.model_validate(department, from_attributes=True).model_dump(mode="json")
        for department in service.list_departments(organization_id)
    ]
    return success_response(
        departments,
        request_id=getattr(request.state, "request_id", ""),
    )
