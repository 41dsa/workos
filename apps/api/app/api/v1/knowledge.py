from uuid import UUID

from fastapi import APIRouter, Request

from apps.api.app.api.v1.schemas.knowledge import (
    ContextBuildRequest,
    DocumentCreateRequest,
    DocumentOut,
    KnowledgeSearchRequest,
    KnowledgeSpaceCreateRequest,
    KnowledgeSpaceOut,
    SearchHitOut,
)
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc
from services.context_service.service import ContextService
from services.knowledge_service.service import KnowledgeService

router = APIRouter(tags=["knowledge"])


@router.get("/knowledge")
def list_knowledge_spaces(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "knowledge", "read")
    service = KnowledgeService(session)
    items = [
        KnowledgeSpaceOut.model_validate(item, from_attributes=True).model_dump(mode="json")
        for item in service.list_spaces()
    ]
    return success_response(items, request_id=getattr(request.state, "request_id", ""))


@router.post("/knowledge")
def create_knowledge_space(
    payload: KnowledgeSpaceCreateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "knowledge", "write")
    service = KnowledgeService(session)
    space = service.create_space(
        name=payload.name,
        description=payload.description,
        visibility=payload.visibility,
    )
    data = KnowledgeSpaceOut.model_validate(space, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/knowledge/{space_id}")
def get_knowledge_space(
    space_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "knowledge", "read")
    service = KnowledgeService(session)
    space = service.get_space(space_id)
    documents = service.list_documents(space_id)
    data = KnowledgeSpaceOut.model_validate(space, from_attributes=True).model_dump(mode="json")
    data["documents"] = [
        DocumentOut.model_validate(doc, from_attributes=True).model_dump(mode="json")
        for doc in documents
    ]
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.post("/knowledge/{space_id}/documents")
def add_document(
    space_id: UUID,
    payload: DocumentCreateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "knowledge", "write")
    service = KnowledgeService(session)
    document = service.add_document(
        space_id,
        name=payload.name,
        content=payload.content,
        source_type=payload.source_type,
        source_uri=payload.source_uri,
        mime_type=payload.mime_type,
        metadata=payload.metadata,
    )
    data = DocumentOut.model_validate(document, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/knowledge/{space_id}/search")
def search_knowledge(
    space_id: UUID,
    payload: KnowledgeSearchRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "knowledge", "read")
    service = KnowledgeService(session)
    hits = service.search(
        space_id,
        query=payload.query,
        limit=payload.limit,
        mode=payload.mode,
    )
    data = [
        SearchHitOut.model_validate(hit, from_attributes=True).model_dump(mode="json")
        for hit in hits
    ]
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.post("/knowledge/{space_id}/reindex")
def reindex_knowledge(
    space_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "knowledge", "write")
    service = KnowledgeService(session)
    result = service.reindex(space_id)
    return success_response(result, request_id=getattr(request.state, "request_id", ""))


@router.post("/context/build")
def build_context(
    payload: ContextBuildRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "knowledge", "read")
    context_service = ContextService(session)
    context = context_service.build(
        user=current_user,
        user_permissions=sorted(current_user.permission_keys()),
        agent_id=payload.agent_id,
        task_id=payload.task_id,
        query=payload.query,
        conversation=payload.conversation,
    )
    return success_response(
        context.to_dict(),
        request_id=getattr(request.state, "request_id", ""),
    )
