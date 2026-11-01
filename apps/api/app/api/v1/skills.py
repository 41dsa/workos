from uuid import UUID

from fastapi import APIRouter, Request

from apps.api.app.api.v1.schemas.agent_platform import SkillCreateRequest, SkillOut
from apps.api.app.application.agent_platform_service import AgentPlatformService
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("")
def list_skills(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "read")
    service = AgentPlatformService(session)
    skills = [
        SkillOut.model_validate(skill, from_attributes=True).model_dump(mode="json")
        for skill in service.list_skills()
    ]
    return success_response(skills, request_id=getattr(request.state, "request_id", ""))


@router.post("")
def create_skill(
    payload: SkillCreateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "write")
    service = AgentPlatformService(session)
    skill = service.create_skill(
        name=payload.name,
        code=payload.code,
        description=payload.description,
        input_schema=payload.input_schema,
        output_schema=payload.output_schema,
        risk_level=payload.risk_level,
        tool_ids=payload.tool_ids,
    )
    data = SkillOut.model_validate(skill, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/{skill_id}")
def get_skill(
    skill_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "read")
    service = AgentPlatformService(session)
    skill = service.get_skill(skill_id)
    data = SkillOut.model_validate(skill, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )
