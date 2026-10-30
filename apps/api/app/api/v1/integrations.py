from uuid import UUID

from fastapi import APIRouter, Request

from apps.api.app.api.v1.schemas.business import (
    IntegrationCreateRequest,
    IntegrationOut,
    IntegrationUpdateRequest,
)
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc
from services.integration_service.service import IntegrationService

router = APIRouter(prefix="/integrations", tags=["integrations"])


def _serialize(item) -> dict:
    return IntegrationOut.model_validate(item, from_attributes=True).model_dump(mode="json")


@router.get("")
def list_integrations(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "integration", "read")
    service = IntegrationService(session)
    return success_response(
        [_serialize(item) for item in service.list_integrations()],
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("")
def create_integration(
    payload: IntegrationCreateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "integration", "write")
    service = IntegrationService(session)
    item = service.create_integration(
        name=payload.name,
        type=payload.type,
        provider=payload.provider,
        config=payload.config,
        credential_id=payload.credential_id,
        status=payload.status,
    )
    return success_response(_serialize(item), request_id=getattr(request.state, "request_id", ""))


@router.get("/{integration_id}")
def get_integration(
    integration_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "integration", "read")
    service = IntegrationService(session)
    item = service.get_integration(integration_id)
    return success_response(_serialize(item), request_id=getattr(request.state, "request_id", ""))


@router.put("/{integration_id}")
def update_integration(
    integration_id: UUID,
    payload: IntegrationUpdateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "integration", "write")
    service = IntegrationService(session)
    item = service.update_integration(
        integration_id,
        name=payload.name,
        config=payload.config,
        status=payload.status,
        credential_id=payload.credential_id,
    )
    return success_response(_serialize(item), request_id=getattr(request.state, "request_id", ""))


@router.post("/{integration_id}/test")
def test_integration(
    integration_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "integration", "write")
    service = IntegrationService(session)
    result = service.test_connection(integration_id)
    return success_response(result, request_id=getattr(request.state, "request_id", ""))


@router.post("/{integration_id}/sync")
def sync_integration(
    integration_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "integration", "write")
    service = IntegrationService(session)
    result = service.sync(integration_id, organization_id=current_user.organization_id)
    return success_response(result, request_id=getattr(request.state, "request_id", ""))


@router.post("/{integration_id}/disconnect")
def disconnect_integration(
    integration_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "integration", "write")
    service = IntegrationService(session)
    item = service.disconnect(integration_id)
    return success_response(_serialize(item), request_id=getattr(request.state, "request_id", ""))
