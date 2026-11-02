from uuid import UUID, uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from domain.agent.entities import Agent, AgentVersion
from domain.skill.entities import Skill
from domain.tool.entities import Tool
from infrastructure.db.models.agent import (
    AgentKnowledgeSpaceModel,
    AgentModel,
    AgentSkillModel,
    AgentToolModel,
    AgentVersionModel,
)
from infrastructure.db.models.skill import SkillModel, SkillToolModel, SkillVersionModel
from infrastructure.db.models.tool import ToolModel


def _to_tool(model: ToolModel) -> Tool:
    return Tool(
        id=model.id,
        name=model.name,
        code=model.code,
        type=model.type,
        description=model.description,
        input_schema=model.input_schema or {},
        output_schema=model.output_schema or {},
        endpoint=model.endpoint,
        credential_id=model.credential_id,
        risk_level=model.risk_level,
        timeout_ms=model.timeout_ms,
        retry_policy=model.retry_policy or {},
        enabled=model.enabled,
        version=model.version,
        created_at=model.created_at,
    )


def _to_skill(model: SkillModel) -> Skill:
    tool_ids = [link.tool_id for link in sorted(model.tools, key=lambda item: item.sort_order)]
    return Skill(
        id=model.id,
        name=model.name,
        code=model.code,
        description=model.description,
        input_schema=model.input_schema or {},
        output_schema=model.output_schema or {},
        risk_level=model.risk_level,
        status=model.status,
        current_version=model.current_version,
        tool_ids=tool_ids,
        created_at=model.created_at,
    )


def _to_agent(model: AgentModel) -> Agent:
    versions = [
        AgentVersion(
            id=version.id,
            agent_id=version.agent_id,
            version=version.version,
            model_id=version.model_id,
            system_prompt=version.system_prompt,
            config=version.config or {},
            status=version.status,
            created_by=version.created_by,
            created_at=version.created_at,
        )
        for version in sorted(model.versions, key=lambda item: item.version)
    ]
    return Agent(
        id=model.id,
        name=model.name,
        code=model.code,
        description=model.description,
        goal=model.goal,
        role=model.role,
        department_id=model.department_id,
        runtime_id=model.runtime_id,
        status=model.status,
        current_version=model.current_version,
        risk_level=model.risk_level,
        created_by=model.created_by,
        skill_ids=[link.skill_id for link in model.skills],
        tool_ids=[link.tool_id for link in model.tools],
        knowledge_space_ids=[],
        versions=versions,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


class AgentPlatformRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_tools(self, *, enabled_only: bool = False) -> list[Tool]:
        statement = select(ToolModel).order_by(ToolModel.code.asc())
        if enabled_only:
            statement = statement.where(ToolModel.enabled.is_(True))
        return [_to_tool(model) for model in self._session.scalars(statement).all()]

    def get_tool(self, tool_id: UUID) -> Tool | None:
        model = self._session.get(ToolModel, tool_id)
        return _to_tool(model) if model else None

    def get_tool_by_code(self, code: str) -> Tool | None:
        model = self._session.scalar(select(ToolModel).where(ToolModel.code == code))
        return _to_tool(model) if model else None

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
        if self.get_tool_by_code(code) is not None:
            raise ValueError(f"Tool code 已存在: {code}")
        model = ToolModel(
            id=uuid4(),
            name=name,
            code=code,
            type=type,
            description=description,
            input_schema=input_schema or {},
            output_schema=output_schema or {},
            endpoint=endpoint,
            risk_level=risk_level,
            timeout_ms=timeout_ms,
            retry_policy={},
            enabled=True,
            version=1,
        )
        self._session.add(model)
        self._session.flush()
        return _to_tool(model)

    def list_skills(self) -> list[Skill]:
        statement = (
            select(SkillModel)
            .options(selectinload(SkillModel.tools))
            .order_by(SkillModel.code.asc())
        )
        return [_to_skill(model) for model in self._session.scalars(statement).all()]

    def get_skill(self, skill_id: UUID) -> Skill | None:
        statement = (
            select(SkillModel)
            .where(SkillModel.id == skill_id)
            .options(selectinload(SkillModel.tools))
        )
        model = self._session.scalar(statement)
        return _to_skill(model) if model else None

    def get_skill_by_code(self, code: str) -> Skill | None:
        statement = (
            select(SkillModel)
            .where(SkillModel.code == code)
            .options(selectinload(SkillModel.tools))
        )
        model = self._session.scalar(statement)
        return _to_skill(model) if model else None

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
        if self.get_skill_by_code(code) is not None:
            raise ValueError(f"Skill code 已存在: {code}")
        model = SkillModel(
            id=uuid4(),
            name=name,
            code=code,
            description=description,
            input_schema=input_schema or {},
            output_schema=output_schema or {},
            risk_level=risk_level,
            status="active",
            current_version=1,
        )
        self._session.add(model)
        self._session.flush()
        self._session.add(
            SkillVersionModel(
                id=uuid4(),
                skill_id=model.id,
                version=1,
                input_schema=input_schema or {},
                output_schema=output_schema or {},
                config={},
                status="published",
            )
        )
        for index, tool_id in enumerate(tool_ids or []):
            self._session.add(
                SkillToolModel(
                    id=uuid4(),
                    skill_id=model.id,
                    tool_id=tool_id,
                    sort_order=index,
                )
            )
        self._session.flush()
        created = self.get_skill(model.id)
        assert created is not None
        return created

    def list_agents(self) -> list[Agent]:
        statement = (
            select(AgentModel)
            .where(AgentModel.status != "deleted")
            .options(
                selectinload(AgentModel.versions),
                selectinload(AgentModel.skills),
                selectinload(AgentModel.tools),
            )
            .order_by(AgentModel.code.asc())
        )
        agents = [_to_agent(model) for model in self._session.scalars(statement).all()]
        for agent in agents:
            agent.knowledge_space_ids = self._knowledge_space_ids(agent.id)
        return agents

    def get_agent(self, agent_id: UUID) -> Agent | None:
        statement = (
            select(AgentModel)
            .where(AgentModel.id == agent_id)
            .options(
                selectinload(AgentModel.versions),
                selectinload(AgentModel.skills),
                selectinload(AgentModel.tools),
            )
        )
        model = self._session.scalar(statement)
        if model is None:
            return None
        agent = _to_agent(model)
        agent.knowledge_space_ids = self._knowledge_space_ids(agent.id)
        return agent

    def get_agent_by_code(self, code: str) -> Agent | None:
        statement = (
            select(AgentModel)
            .where(AgentModel.code == code)
            .options(
                selectinload(AgentModel.versions),
                selectinload(AgentModel.skills),
                selectinload(AgentModel.tools),
            )
        )
        model = self._session.scalar(statement)
        if model is None:
            return None
        agent = _to_agent(model)
        agent.knowledge_space_ids = self._knowledge_space_ids(agent.id)
        return agent

    def create_agent(
        self,
        *,
        name: str,
        code: str,
        goal: str,
        created_by: UUID,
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
        agent = AgentModel(
            id=uuid4(),
            name=name,
            code=code,
            description=description,
            goal=goal,
            role=role,
            department_id=department_id,
            runtime_id=runtime_id,
            status="draft",
            current_version=1,
            risk_level=risk_level,
            created_by=created_by,
        )
        self._session.add(agent)
        self._session.flush()

        self._session.add(
            AgentVersionModel(
                id=uuid4(),
                agent_id=agent.id,
                version=1,
                model_id=model_id,
                system_prompt=system_prompt,
                config={},
                status="draft",
                created_by=created_by,
            )
        )
        for skill_id in skill_ids or []:
            self._session.add(AgentSkillModel(id=uuid4(), agent_id=agent.id, skill_id=skill_id))
        for tool_id in tool_ids or []:
            self._session.add(AgentToolModel(id=uuid4(), agent_id=agent.id, tool_id=tool_id))
        for knowledge_space_id in knowledge_space_ids or []:
            self._session.add(
                AgentKnowledgeSpaceModel(
                    id=uuid4(),
                    agent_id=agent.id,
                    knowledge_space_id=knowledge_space_id,
                )
            )
        self._session.flush()
        created = self.get_agent(agent.id)
        assert created is not None
        return created

    def update_agent(
        self,
        agent_id: UUID,
        updates: dict,
        *,
        mark_draft: bool = True,
    ) -> Agent:
        model = self._session.get(AgentModel, agent_id)
        if model is None:
            raise KeyError(agent_id)

        if "name" in updates:
            model.name = updates["name"]
        if "goal" in updates:
            model.goal = updates["goal"]
        if "description" in updates:
            model.description = updates["description"]
        if "role" in updates:
            model.role = updates["role"]
        if "department_id" in updates:
            model.department_id = updates["department_id"]
        if "runtime_id" in updates:
            model.runtime_id = updates["runtime_id"]
        if "risk_level" in updates:
            model.risk_level = updates["risk_level"]
        if mark_draft and model.status == "published":
            model.status = "draft"

        current_version = next(
            (version for version in model.versions if version.version == model.current_version),
            None,
        )
        if current_version is not None:
            if "system_prompt" in updates:
                current_version.system_prompt = updates["system_prompt"]
            if "model_id" in updates:
                current_version.model_id = updates["model_id"]
            if "version_config" in updates and updates["version_config"] is not None:
                merged = dict(current_version.config or {})
                incoming = updates["version_config"]
                if not isinstance(incoming, dict):
                    raise ValueError("version_config must be an object")
                for key, value in incoming.items():
                    if value is None:
                        merged.pop(key, None)
                    else:
                        merged[key] = value
                current_version.config = merged
            if mark_draft:
                current_version.status = "draft"

        if "skill_ids" in updates:
            skill_ids = updates["skill_ids"] or []
            self._session.execute(
                delete(AgentSkillModel).where(AgentSkillModel.agent_id == agent_id)
            )
            for skill_id in skill_ids:
                self._session.add(
                    AgentSkillModel(id=uuid4(), agent_id=agent_id, skill_id=skill_id)
                )

        if "tool_ids" in updates:
            tool_ids = updates["tool_ids"] or []
            self._session.execute(
                delete(AgentToolModel).where(AgentToolModel.agent_id == agent_id)
            )
            for tool_id in tool_ids:
                self._session.add(AgentToolModel(id=uuid4(), agent_id=agent_id, tool_id=tool_id))

        if "knowledge_space_ids" in updates:
            knowledge_space_ids = updates["knowledge_space_ids"] or []
            self._session.execute(
                delete(AgentKnowledgeSpaceModel).where(
                    AgentKnowledgeSpaceModel.agent_id == agent_id
                )
            )
            for knowledge_space_id in knowledge_space_ids:
                self._session.add(
                    AgentKnowledgeSpaceModel(
                        id=uuid4(),
                        agent_id=agent_id,
                        knowledge_space_id=knowledge_space_id,
                    )
                )

        self._session.flush()
        agent = self.get_agent(agent_id)
        assert agent is not None
        return agent

    def publish_agent(self, agent_id: UUID) -> Agent:
        model = self._session.get(AgentModel, agent_id)
        if model is None:
            raise KeyError(agent_id)
        model.status = "published"
        for version in model.versions:
            if version.version == model.current_version:
                version.status = "published"
        self._session.flush()
        agent = self.get_agent(agent_id)
        assert agent is not None
        return agent

    def pause_agent(self, agent_id: UUID) -> Agent:
        model = self._session.get(AgentModel, agent_id)
        if model is None:
            raise KeyError(agent_id)
        model.status = "paused"
        self._session.flush()
        agent = self.get_agent(agent_id)
        assert agent is not None
        return agent

    def delete_agent(self, agent_id: UUID) -> Agent:
        """Soft-delete so historical tasks keep agent_id FK."""
        model = self._session.get(AgentModel, agent_id)
        if model is None or model.status == "deleted":
            raise KeyError(agent_id)
        model.status = "deleted"
        self._session.flush()
        # Re-read without list filter: status is deleted.
        statement = (
            select(AgentModel)
            .where(AgentModel.id == agent_id)
            .options(
                selectinload(AgentModel.versions),
                selectinload(AgentModel.skills),
                selectinload(AgentModel.tools),
            )
        )
        refreshed = self._session.scalar(statement)
        assert refreshed is not None
        agent = _to_agent(refreshed)
        agent.knowledge_space_ids = self._knowledge_space_ids(agent.id)
        return agent

    def _knowledge_space_ids(self, agent_id: UUID) -> list[UUID]:
        statement = select(AgentKnowledgeSpaceModel.knowledge_space_id).where(
            AgentKnowledgeSpaceModel.agent_id == agent_id
        )
        return list(self._session.scalars(statement).all())
