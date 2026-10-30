from uuid import UUID

from fastapi import APIRouter, Request

from apps.api.app.api.v1.schemas.approval import (
    ApprovalDecisionRequest,
    ApprovalDelegateRequest,
    ApprovalModifyRequest,
    ApprovalOut,
    PolicyOut,
)
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc
from infrastructure.db.models.policy import PolicyModel
from services.approval_service.service import ApprovalService
from sqlalchemy import select

router = APIRouter(tags=["approvals"])


@router.get("/approvals")
def list_approvals(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
    status: str | None = None,
) -> dict:
    identity_service.require_permission(current_user, "approval", "read")
    service = ApprovalService(session)
    items = [
        ApprovalOut.model_validate(item, from_attributes=True).model_dump(mode="json")
        for item in service.list_approvals(status=status)
    ]
    return success_response(items, request_id=getattr(request.state, "request_id", ""))


@router.get("/approvals/{approval_id}")
def get_approval(
    approval_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "approval", "read")
    service = ApprovalService(session)
    item = service.get_approval(approval_id)
    data = ApprovalOut.model_validate(item, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/approvals/{approval_id}/approve")
def approve(
    approval_id: UUID,
    payload: ApprovalDecisionRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "approval", "decide")
    service = ApprovalService(session)
    item = service.approve(
        approval_id,
        approver_id=current_user.id,
        comment=payload.comment,
    )
    data = ApprovalOut.model_validate(item, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/approvals/{approval_id}/reject")
def reject(
    approval_id: UUID,
    payload: ApprovalDecisionRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "approval", "decide")
    service = ApprovalService(session)
    item = service.reject(
        approval_id,
        approver_id=current_user.id,
        comment=payload.comment,
    )
    data = ApprovalOut.model_validate(item, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/approvals/{approval_id}/modify")
def modify(
    approval_id: UUID,
    payload: ApprovalModifyRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "approval", "decide")
    service = ApprovalService(session)
    item = service.modify(
        approval_id,
        approver_id=current_user.id,
        proposed_action=payload.proposed_action,
        comment=payload.comment,
    )
    data = ApprovalOut.model_validate(item, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/approvals/{approval_id}/delegate")
def delegate(
    approval_id: UUID,
    payload: ApprovalDelegateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "approval", "decide")
    service = ApprovalService(session)
    item = service.delegate(
        approval_id,
        to_user_id=payload.to_user_id,
        comment=payload.comment,
    )
    data = ApprovalOut.model_validate(item, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/policies")
def list_policies(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "permission", "read")
    policies = session.scalars(select(PolicyModel).order_by(PolicyModel.created_at.asc())).all()
    items = [
        PolicyOut.model_validate(policy, from_attributes=True).model_dump(mode="json")
        for policy in policies
    ]
    return success_response(items, request_id=getattr(request.state, "request_id", ""))
