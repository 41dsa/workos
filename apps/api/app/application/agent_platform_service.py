from uuid import UUID

from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import NotFoundError, ValidationFailedError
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

    def list_skills(self) -> list[Skill]:
        return self._repo.list_skills()

    def get_skill(self, skill_id: UUID) -> Skill:
        skill = self._repo.get_skill(skill_id)
        if skill is None:
            raise NotFoundError("Skill 不存在")
        return skill

    def list_agents(self) -> list[Agent]:
        return self._repo.list_agents()

    def get_agent(self, agent_id: UUID) -> Agent:
        agent = self._repo.get_agent(agent_id)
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
