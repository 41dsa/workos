from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import NotFoundError, ValidationFailedError
from domain.knowledge.entities import Document, KnowledgeSpace, Memory, SearchHit
from infrastructure.db.models.knowledge import (
    DocumentChunkModel,
    DocumentModel,
    KnowledgeSpaceModel,
    MemoryModel,
)
from services.knowledge_service.embeddings import (
    cosine_similarity,
    embed_text,
    embed_texts,
    keyword_score,
)


class KnowledgeService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_spaces(self) -> list[KnowledgeSpace]:
        spaces = list(
            self._session.scalars(select(KnowledgeSpaceModel).order_by(KnowledgeSpaceModel.name)).all()
        )
        return [self._to_space(space) for space in spaces]

    def get_space(self, space_id: UUID) -> KnowledgeSpace:
        model = self._session.get(KnowledgeSpaceModel, space_id)
        if model is None:
            raise NotFoundError("Knowledge space 不存在")
        return self._to_space(model)

    def create_space(
        self,
        *,
        name: str,
        description: str | None = None,
        visibility: str = "internal",
    ) -> KnowledgeSpace:
        model = KnowledgeSpaceModel(
            id=uuid4(),
            name=name,
            description=description,
            visibility=visibility,
        )
        self._session.add(model)
        self._session.commit()
        self._session.refresh(model)
        return self._to_space(model)

    def list_documents(self, space_id: UUID) -> list[Document]:
        self.get_space(space_id)
        rows = list(
            self._session.scalars(
                select(DocumentModel)
                .where(DocumentModel.knowledge_space_id == space_id)
                .order_by(DocumentModel.created_at.desc())
            ).all()
        )
        return [self._to_document(row) for row in rows]

    def add_document(
        self,
        space_id: UUID,
        *,
        name: str,
        content: str,
        source_type: str | None = "manual",
        source_uri: str | None = None,
        mime_type: str | None = "text/plain",
        metadata: dict | None = None,
    ) -> Document:
        self.get_space(space_id)
        if not content.strip():
            raise ValidationFailedError("文档内容不能为空")

        document = DocumentModel(
            id=uuid4(),
            knowledge_space_id=space_id,
            name=name,
            source_type=source_type,
            source_uri=source_uri,
            mime_type=mime_type,
            size_bytes=len(content.encode("utf-8")),
            status="ready",
            metadata_=metadata or {},
        )
        self._session.add(document)
        self._session.flush()
        self._index_document(document, content)
        self._session.commit()
        self._session.refresh(document)
        return self._to_document(document)

    def reindex(self, space_id: UUID) -> dict:
        documents = list(
            self._session.scalars(
                select(DocumentModel).where(DocumentModel.knowledge_space_id == space_id)
            ).all()
        )
        reindexed = 0
        for document in documents:
            content = (document.metadata_ or {}).get("content")
            if not content:
                chunks = list(
                    self._session.scalars(
                        select(DocumentChunkModel)
                        .where(DocumentChunkModel.document_id == document.id)
                        .order_by(DocumentChunkModel.chunk_index)
                    ).all()
                )
                content = "\n".join(chunk.content for chunk in chunks)
            if not content:
                continue
            self._session.execute(
                delete(DocumentChunkModel).where(DocumentChunkModel.document_id == document.id)
            )
            self._index_document(document, str(content))
            document.status = "ready"
            reindexed += 1
        self._session.commit()
        return {"knowledge_space_id": str(space_id), "reindexed": reindexed}

    def search(
        self,
        space_id: UUID,
        *,
        query: str,
        limit: int = 5,
        mode: str = "hybrid",
    ) -> list[SearchHit]:
        self.get_space(space_id)
        if not query.strip():
            raise ValidationFailedError("query 不能为空")

        chunks = list(
            self._session.scalars(
                select(DocumentChunkModel).where(DocumentChunkModel.knowledge_space_id == space_id)
            ).all()
        )
        query_embedding = embed_text(query)
        scored: list[SearchHit] = []
        for chunk in chunks:
            document = self._session.get(DocumentModel, chunk.document_id)
            kw = keyword_score(query, chunk.content)
            sem = cosine_similarity(query_embedding, chunk.embedding)
            if mode == "keyword":
                score, method = kw, "keyword"
            elif mode == "semantic":
                score, method = sem, "semantic"
            else:
                score = (0.55 * kw) + (0.45 * sem)
                method = "hybrid"
            if score <= 0:
                continue
            scored.append(
                SearchHit(
                    document_id=chunk.document_id,
                    knowledge_space_id=space_id,
                    chunk_id=chunk.id,
                    content=chunk.content,
                    score=round(float(score), 4),
                    method=method,
                    document_name=document.name if document else None,
                    metadata=chunk.metadata_ or {},
                )
            )
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[: max(1, min(limit, 50))]

    def create_memory(
        self,
        *,
        scope: str,
        content: str,
        user_id: UUID | None = None,
        agent_id: UUID | None = None,
        importance: float | None = None,
        metadata: dict | None = None,
    ) -> Memory:
        model = MemoryModel(
            id=uuid4(),
            scope=scope,
            content=content,
            user_id=user_id,
            agent_id=agent_id,
            importance=importance,
            metadata_=metadata or {},
        )
        self._session.add(model)
        self._session.commit()
        self._session.refresh(model)
        return self._to_memory(model)

    def list_memories(
        self,
        *,
        user_id: UUID | None = None,
        agent_id: UUID | None = None,
        scope: str | None = None,
    ) -> list[Memory]:
        statement = select(MemoryModel)
        if user_id is not None:
            statement = statement.where(MemoryModel.user_id == user_id)
        if agent_id is not None:
            statement = statement.where(MemoryModel.agent_id == agent_id)
        if scope is not None:
            statement = statement.where(MemoryModel.scope == scope)
        statement = statement.order_by(MemoryModel.created_at.desc())
        return [self._to_memory(row) for row in self._session.scalars(statement).all()]

    def _index_document(self, document: DocumentModel, content: str) -> None:
        chunks = self._split_chunks(content)
        meta = dict(document.metadata_ or {})
        meta["content"] = content
        document.metadata_ = meta
        # Batch embed when SiliconFlow is configured; mock path is also fine one-by-one via embed_texts
        vectors = embed_texts(chunks)
        for index, chunk_text in enumerate(chunks):
            self._session.add(
                DocumentChunkModel(
                    id=uuid4(),
                    document_id=document.id,
                    knowledge_space_id=document.knowledge_space_id,
                    chunk_index=index,
                    content=chunk_text,
                    embedding=vectors[index],
                    metadata_={"char_count": len(chunk_text)},
                )
            )

    def _split_chunks(self, content: str, max_chars: int = 480) -> list[str]:
        text = content.strip()
        if len(text) <= max_chars:
            return [text]
        parts: list[str] = []
        start = 0
        while start < len(text):
            parts.append(text[start : start + max_chars])
            start += max_chars
        return parts

    def _to_space(self, model: KnowledgeSpaceModel) -> KnowledgeSpace:
        count = self._session.scalar(
            select(func.count())
            .select_from(DocumentModel)
            .where(DocumentModel.knowledge_space_id == model.id)
        )
        return KnowledgeSpace(
            id=model.id,
            name=model.name,
            description=model.description,
            visibility=model.visibility,
            permission_policy_id=model.permission_policy_id,
            document_count=int(count or 0),
            created_at=model.created_at,
        )

    def _to_document(self, model: DocumentModel) -> Document:
        return Document(
            id=model.id,
            knowledge_space_id=model.knowledge_space_id,
            name=model.name,
            status=model.status,
            source_type=model.source_type,
            source_uri=model.source_uri,
            mime_type=model.mime_type,
            size_bytes=model.size_bytes,
            metadata=model.metadata_ or {},
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    def _to_memory(self, model: MemoryModel) -> Memory:
        return Memory(
            id=model.id,
            scope=model.scope,
            content=model.content,
            user_id=model.user_id,
            agent_id=model.agent_id,
            metadata=model.metadata_ or {},
            importance=model.importance,
            expires_at=model.expires_at,
            created_at=model.created_at,
        )
