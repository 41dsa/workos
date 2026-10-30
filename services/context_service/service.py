from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from domain.context.entities import (
    ExecutionContext,
    KnowledgeContextItem,
    MemoryContextItem,
    OrganizationContext,
    PermissionContext,
    TaskContext,
    UserContext,
)
from domain.identity.entities import User
from infrastructure.db.models.agent import AgentKnowledgeSpaceModel, AgentModel
from infrastructure.db.models.organization import OrganizationModel
from infrastructure.db.models.task import TaskModel
from services.business_object_service.service import BusinessObjectService
from services.knowledge_service.service import KnowledgeService


class ContextService:
    """Builds ExecutionContext with User ∩ Agent ∩ Data permission filtering."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._knowledge = KnowledgeService(session)
        self._business = BusinessObjectService(session)

    def build(
        self,
        *,
        user: User,
        user_permissions: list[str],
        agent_id: UUID | None = None,
        task_id: UUID | None = None,
        query: str | None = None,
        conversation: dict[str, Any] | None = None,
    ) -> ExecutionContext:
        filtered_out: list[str] = []
        has_knowledge_read = "knowledge:read" in user_permissions or "agent:read" in user_permissions
        has_business_read = "business_object:read" in user_permissions

        org = None
        if user.organization_id:
            org = self._session.get(OrganizationModel, user.organization_id)

        agent = self._session.get(AgentModel, agent_id) if agent_id else None
        agent_space_ids: set[UUID] = set()
        if agent is not None:
            agent_space_ids = set(
                self._session.scalars(
                    select(AgentKnowledgeSpaceModel.knowledge_space_id).where(
                        AgentKnowledgeSpaceModel.agent_id == agent.id
                    )
                ).all()
            )

        knowledge_items: list[KnowledgeContextItem] = []
        if query and has_knowledge_read:
            spaces = self._knowledge.list_spaces()
            for space in spaces:
                if agent is not None and agent_space_ids and space.id not in agent_space_ids:
                    filtered_out.append(f"knowledge_space:{space.id}:agent_not_bound")
                    continue
                if space.visibility == "private" and "knowledge:admin" not in user_permissions:
                    filtered_out.append(f"knowledge_space:{space.id}:visibility")
                    continue
                hits = self._knowledge.search(space.id, query=query, limit=3, mode="hybrid")
                if hits:
                    knowledge_items.append(
                        KnowledgeContextItem(
                            space_id=space.id,
                            space_name=space.name,
                            hits=[
                                {
                                    "document_id": str(hit.document_id),
                                    "document_name": hit.document_name,
                                    "chunk_id": str(hit.chunk_id),
                                    "content": hit.content,
                                    "score": hit.score,
                                    "method": hit.method,
                                }
                                for hit in hits
                            ],
                        )
                    )
        elif query and not has_knowledge_read:
            filtered_out.append("knowledge:permission_denied")

        memories: list[MemoryContextItem] = []
        if has_knowledge_read:
            for memory in self._knowledge.list_memories(user_id=user.id):
                memories.append(
                    MemoryContextItem(
                        id=memory.id,
                        scope=memory.scope,
                        content=memory.content,
                        importance=memory.importance,
                    )
                )
            if agent_id is not None:
                for memory in self._knowledge.list_memories(agent_id=agent_id):
                    if any(item.id == memory.id for item in memories):
                        continue
                    memories.append(
                        MemoryContextItem(
                            id=memory.id,
                            scope=memory.scope,
                            content=memory.content,
                            importance=memory.importance,
                        )
                    )

        task_ctx = TaskContext()
        if task_id is not None:
            task = self._session.get(TaskModel, task_id)
            if task is not None:
                task_ctx = TaskContext(
                    task_id=task.id,
                    title=task.title,
                    status=task.status,
                    input=task.input or {},
                )

        business_objects: list[dict[str, Any]] = []
        if query and has_business_read:
            for item in self._business.search_for_context(query, limit=8):
                business_objects.append(
                    {
                        "id": str(item.id),
                        "object_type": item.object_type,
                        "name": item.name,
                        "source_system": item.source_system,
                        "source_id": item.source_id,
                        "data": item.data,
                    }
                )
        elif query and not has_business_read:
            filtered_out.append("business_object:permission_denied")

        return ExecutionContext(
            user=UserContext(
                id=user.id,
                username=user.username,
                display_name=user.display_name,
                organization_id=user.organization_id,
                roles=[role.code for role in user.roles],
            ),
            organization=OrganizationContext(
                id=org.id if org else user.organization_id,
                name=org.name if org else None,
                code=org.code if org else None,
            ),
            permissions=PermissionContext(permissions=list(user_permissions)),
            knowledge=knowledge_items,
            memories=memories,
            business_objects=business_objects,
            task=task_ctx,
            conversation=conversation,
            filtered_out=filtered_out,
        )
