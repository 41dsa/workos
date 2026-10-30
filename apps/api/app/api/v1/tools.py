from uuid import UUID

from fastapi import APIRouter, Request

from apps.api.app.api.v1.schemas.agent_platform import ToolOut
from apps.api.app.application.agent_platform_service import AgentPlatformService
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc

router = APIRouter(prefix="/tools", tags=["tools"])


@router.get("")
def list_tools(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "read")
    service = AgentPlatformService(session)
    tools = [
        ToolOut.model_validate(tool, from_attributes=True).model_dump(mode="json")
        for tool in service.list_tools()
    ]
    return success_response(tools, request_id=getattr(request.state, "request_id", ""))


@router.get("/{tool_id}")
def get_tool(
    tool_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "read")
    service = AgentPlatformService(session)
    tool = service.get_tool(tool_id)
    data = ToolOut.model_validate(tool, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )
