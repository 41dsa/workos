from uuid import UUID

from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import NotFoundError, ValidationFailedError
from domain.agent.catalog import is_system_protected_agent
from domain.agent.entities import Agent
from domain.identity.entities import User
from domain.skill.entities import Skill
from domain.tool.entities import Tool
from infrastructure.db.repositories.agent_platform_repository import AgentPlatformRepository


class AgentPlatformService:
    def __init__(self, session: Session) -> None:
        self._repo = AgentPlatformRepository(session)
        self._session = session

    def list_tools(self) -> list[Tool]:
        return self._repo.list_tools()

    def get_tool(self, tool_id: UUID) -> Tool:
        tool = self._repo.get_tool(tool_id)
        if tool is None:
            raise NotFoundError("Tool 不存在")
        return tool

    def create_tool(
        self,
        *,
        name: str,
        code: str,
        type: str = "api",
        description: str | None = None,
        input_schema: dict | None = None,
        output_schema: dict | None = None,
        endpoint: str | None = None,
        risk_level: str = "R1",
        timeout_ms: int = 30000,
    ) -> Tool:
        try:
            tool = self._repo.create_tool(
                name=name,
                code=code,
                type=type,
                description=description,
                input_schema=input_schema,
                output_schema=output_schema,
                endpoint=endpoint,
                risk_level=risk_level,
                timeout_ms=timeout_ms,
            )
        except ValueError as exc:
            raise ValidationFailedError(str(exc)) from exc
        self._session.commit()
        return tool

    def list_skills(self) -> list[Skill]:
        return self._repo.list_skills()

    def get_skill(self, skill_id: UUID) -> Skill:
        skill = self._repo.get_skill(skill_id)
        if skill is None:
            raise NotFoundError("Skill 不存在")
        return skill

    def create_skill(
        self,
        *,
        name: str,
        code: str,
        description: str | None = None,
        input_schema: dict | None = None,
        output_schema: dict | None = None,
        risk_level: str = "R1",
        tool_ids: list[UUID] | None = None,
    ) -> Skill:
        try:
            skill = self._repo.create_skill(
                name=name,
                code=code,
                description=description,
                input_schema=input_schema,
                output_schema=output_schema,
                risk_level=risk_level,
                tool_ids=tool_ids,
            )
        except ValueError as exc:
            raise ValidationFailedError(str(exc)) from exc
        self._session.commit()
        return skill

    def list_agents(self) -> list[Agent]:
        return self._repo.list_agents()

    def get_agent(self, agent_id: UUID) -> Agent:
        agent = self._repo.get_agent(agent_id)
        if agent is not None and agent.status == "deleted":
            raise NotFoundError("Agent 不存在")
        if agent is None:
            raise NotFoundError("Agent 不存在")
        return agent

    def create_agent(
        self,
        *,
        actor: User,
        name: str,
        code: str,
        goal: str,
        description: str | None = None,
        role: str | None = None,
        department_id: UUID | None = None,
        runtime_id: UUID | None = None,
        risk_level: str = "R2",
        system_prompt: str | None = None,
        model_id: UUID | None = None,
        skill_ids: list[UUID] | None = None,
        tool_ids: list[UUID] | None = None,
        knowledge_space_ids: list[UUID] | None = None,
    ) -> Agent:
        if self._repo.get_agent_by_code(code) is not None:
            raise ValidationFailedError(f"Agent code 已存在: {code}")
        agent = self._repo.create_agent(
            name=name,
            code=code,
            goal=goal,
            created_by=actor.id,
            description=description,
            role=role,
            department_id=department_id,
            runtime_id=runtime_id,
            risk_level=risk_level,
            system_prompt=system_prompt,
            model_id=model_id,
            skill_ids=skill_ids,
            tool_ids=tool_ids,
            knowledge_space_ids=knowledge_space_ids,
        )
        self._session.commit()
        return agent

    def update_agent(
        self,
        agent_id: UUID,
        updates: dict,
        *,
        actor_id: UUID | None = None,
    ) -> Agent:
        before = self.get_agent(agent_id)
        try:
            agent = self._repo.update_agent(agent_id, updates, mark_draft=True)
        except KeyError as exc:
            raise NotFoundError("Agent 不存在") from exc
        except ValueError as exc:
            raise ValidationFailedError(str(exc)) from exc

        from services.audit_service.service import AuditService

        AuditService(self._session).write(
            actor_type="user",
            actor_id=actor_id,
            action="agent.updated",
            resource_type="agent",
            resource_id=agent.id,
            before_data={
                "name": before.name,
                "goal": before.goal,
                "risk_level": before.risk_level,
                "runtime_id": str(before.runtime_id) if before.runtime_id else None,
                "status": before.status,
            },
            after_data={
                "name": agent.name,
                "goal": agent.goal,
                "risk_level": agent.risk_level,
                "runtime_id": str(agent.runtime_id) if agent.runtime_id else None,
                "status": agent.status,
            },
        )
        self._session.commit()
        return agent

    def publish_agent(self, agent_id: UUID) -> Agent:
        try:
            agent = self._repo.publish_agent(agent_id)
        except KeyError as exc:
            raise NotFoundError("Agent 不存在") from exc
        self._session.commit()
        return agent

    def pause_agent(self, agent_id: UUID) -> Agent:
        try:
            agent = self._repo.pause_agent(agent_id)
        except KeyError as exc:
            raise NotFoundError("Agent 不存在") from exc
        self._session.commit()
        return agent

    def delete_agent(self, agent_id: UUID, *, actor_id: UUID | None = None) -> Agent:
        agent = self.get_agent(agent_id)
        if is_system_protected_agent(agent.code):
            raise ValidationFailedError("系统预置 AI 员工不可删除，可暂停或停用")
        try:
            deleted = self._repo.delete_agent(agent_id)
        except KeyError as exc:
            raise NotFoundError("Agent 不存在") from exc
        _ = actor_id
        self._session.commit()
        return deleted
