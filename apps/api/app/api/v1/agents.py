from uuid import UUID

from fastapi import APIRouter, Request

from fastapi import Query

from apps.api.app.api.v1.schemas.agent_platform import (
    AgentCreateRequest,
    AgentOut,
    AgentPlanPreviewRequest,
    AgentUpdateRequest,
)
from apps.api.app.application.agent_platform_service import AgentPlatformService
from apps.api.app.common.exceptions import ValidationFailedError
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc
from domain.agent.catalog import is_agent_visible
from services.planner.plan_builder import preview_customer_service_plan

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("")
def list_agents(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
    include_hidden: bool = Query(
        default=False,
        description="Include legacy/hidden agents (sales/scm/shells). Default product list only.",
    ),
) -> dict:
    identity_service.require_permission(current_user, "agent", "read")
    service = AgentPlatformService(session)
    agents = []
    for agent in service.list_agents():
        if not include_hidden and not is_agent_visible(agent.code):
            continue
        agents.append(AgentOut.model_validate(agent, from_attributes=True).model_dump(mode="json"))
    return success_response(agents, request_id=getattr(request.state, "request_id", ""))


@router.post("")
def create_agent(
    payload: AgentCreateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "write")
    service = AgentPlatformService(session)
    agent = service.create_agent(
        actor=current_user,
        name=payload.name,
        code=payload.code,
        goal=payload.goal,
        description=payload.description,
        role=payload.role,
        department_id=payload.department_id,
        runtime_id=payload.runtime_id,
        risk_level=payload.risk_level,
        system_prompt=payload.system_prompt,
        model_id=payload.model_id,
        skill_ids=payload.skill_ids,
        tool_ids=payload.tool_ids,
        knowledge_space_ids=payload.knowledge_space_ids,
    )
    data = AgentOut.model_validate(agent, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/{agent_id}")
def get_agent(
    agent_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "read")
    service = AgentPlatformService(session)
    agent = service.get_agent(agent_id)
    data = AgentOut.model_validate(agent, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.put("/{agent_id}")
def update_agent(
    agent_id: UUID,
    payload: AgentUpdateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "write")
    service = AgentPlatformService(session)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise ValidationFailedError("未提供可更新字段")
    agent = service.update_agent(agent_id, updates, actor_id=current_user.id)
    data = AgentOut.model_validate(agent, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/{agent_id}/preview-plan")
def preview_agent_plan(
    agent_id: UUID,
    payload: AgentPlanPreviewRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    """Preview execution steps for an agent (CS uses bindings + version_config)."""
    identity_service.require_permission(current_user, "agent", "read")
    service = AgentPlatformService(session)
    agent = service.get_agent(agent_id)
    version_config = payload.version_config
    if not isinstance(version_config, dict):
        current = next(
            (item for item in agent.versions if item.version == agent.current_version),
            None,
        )
        version_config = dict(current.config or {}) if current else {}

    tools = {tool.id: tool for tool in service.list_tools()}
    selected_ids = payload.tool_ids if payload.tool_ids is not None else agent.tool_ids
    selected = [tools[tid] for tid in selected_ids if tid in tools]
    codes = [tool.code for tool in selected if tool.enabled]
    risks = {tool.code: tool.risk_level for tool in selected}

    if agent.code == "customer-service-agent":
        steps = preview_customer_service_plan(
            bound_tool_codes=codes,
            version_config=version_config,
            tool_risk_levels=risks,
        )
    else:
        from services.planner.plan_builder import build_execution_plan, plan_to_dict

        plan = build_execution_plan(
            task_id="preview",
            agent_code=agent.code,
            input_data={},
            bound_tool_codes=codes,
            version_config=version_config,
            tool_risk_levels=risks,
        )
        steps = plan_to_dict(plan)["steps"]

    return success_response(
        {"agent_code": agent.code, "steps": steps},
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/{agent_id}/versions")
def list_agent_versions(
    agent_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "read")
    service = AgentPlatformService(session)
    agent = service.get_agent(agent_id)
    data = AgentOut.model_validate(agent, from_attributes=True)
    return success_response(
        [version.model_dump(mode="json") for version in data.versions],
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/{agent_id}/publish")
def publish_agent(
    agent_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "write")
    service = AgentPlatformService(session)
    agent = service.publish_agent(agent_id)
    data = AgentOut.model_validate(agent, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/{agent_id}/pause")
def pause_agent(
    agent_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "write")
    service = AgentPlatformService(session)
    agent = service.pause_agent(agent_id)
    data = AgentOut.model_validate(agent, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.delete("/{agent_id}")
def delete_agent(
    agent_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "write")
    service = AgentPlatformService(session)
    agent = service.delete_agent(agent_id, actor_id=current_user.id)
    data = AgentOut.model_validate(agent, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )
