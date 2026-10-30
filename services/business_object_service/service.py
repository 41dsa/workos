from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import NotFoundError
from domain.business_object.entities import BusinessObject, BusinessObjectRelation
from infrastructure.db.models.business import BusinessObjectModel

TYPED_ENDPOINTS = {
    "customers": "customer",
    "products": "product",
    "orders": "order",
    "suppliers": "supplier",
    "projects": "project",
    "tickets": "ticket",
}


class BusinessObjectService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_objects(
        self,
        *,
        object_type: str | None = None,
        organization_id: UUID | None = None,
        q: str | None = None,
    ) -> list[BusinessObject]:
        statement = select(BusinessObjectModel).order_by(BusinessObjectModel.updated_at.desc())
        if object_type:
            statement = statement.where(BusinessObjectModel.object_type == object_type)
        if organization_id:
            statement = statement.where(BusinessObjectModel.organization_id == organization_id)
        if q:
            like = f"%{q}%"
            statement = statement.where(
                or_(
                    BusinessObjectModel.name.ilike(like),
                    BusinessObjectModel.source_id.ilike(like),
                )
            )
        return [self._to_entity(row) for row in self._session.scalars(statement).all()]

    def get_object(self, object_id: UUID) -> BusinessObject:
        model = self._session.get(BusinessObjectModel, object_id)
        if model is None:
            raise NotFoundError("Business object 不存在")
        return self._to_entity(model)

    def upsert(
        self,
        *,
        object_type: str,
        name: str | None,
        data: dict,
        source_system: str | None,
        source_id: str | None,
        organization_id: UUID | None = None,
        owner_id: UUID | None = None,
    ) -> BusinessObject:
        model = None
        if source_system and source_id:
            model = self._session.scalar(
                select(BusinessObjectModel).where(
                    BusinessObjectModel.object_type == object_type,
                    BusinessObjectModel.source_system == source_system,
                    BusinessObjectModel.source_id == source_id,
                )
            )
        if model is None:
            model = BusinessObjectModel(
                id=uuid4(),
                object_type=object_type,
                source_system=source_system,
                source_id=source_id,
                name=name,
                data=data,
                organization_id=organization_id,
                owner_id=owner_id,
            )
            self._session.add(model)
        else:
            model.name = name
            model.data = data
            if organization_id is not None:
                model.organization_id = organization_id
            if owner_id is not None:
                model.owner_id = owner_id
        self._session.flush()
        return self._to_entity(model)

    def relations(self, object_id: UUID) -> list[BusinessObjectRelation]:
        source = self.get_object(object_id)
        data = source.data or {}
        relations: list[BusinessObjectRelation] = []
        mapping = {
            "customer_source_id": ("customer_of", "customer"),
            "product_source_id": ("product_of", "product"),
            "supplier_source_id": ("supplier_of", "supplier"),
            "order_source_id": ("order_of", "order"),
        }
        for key, (relation_type, object_type) in mapping.items():
            source_id = data.get(key)
            if not source_id:
                continue
            target = self._session.scalar(
                select(BusinessObjectModel).where(
                    BusinessObjectModel.object_type == object_type,
                    BusinessObjectModel.source_id == str(source_id),
                )
            )
            if target is not None:
                relations.append(
                    BusinessObjectRelation(relation_type=relation_type, target=self._to_entity(target))
                )

        # Reverse: find objects that point to this source_id.
        if source.source_id:
            reverse_keys = {
                "customer": "customer_source_id",
                "product": "product_source_id",
                "supplier": "supplier_source_id",
                "order": "order_source_id",
            }
            field = reverse_keys.get(source.object_type)
            if field:
                for row in self._session.scalars(select(BusinessObjectModel)).all():
                    if (row.data or {}).get(field) == source.source_id and row.id != source.id:
                        relations.append(
                            BusinessObjectRelation(
                                relation_type=f"related_{row.object_type}",
                                target=self._to_entity(row),
                            )
                        )
        return relations

    def search_for_context(self, query: str, *, limit: int = 8) -> list[BusinessObject]:
        if not query.strip():
            return []
        like = f"%{query.strip()}%"
        statement = (
            select(BusinessObjectModel)
            .where(
                or_(
                    BusinessObjectModel.name.ilike(like),
                    BusinessObjectModel.source_id.ilike(like),
                )
            )
            .order_by(BusinessObjectModel.updated_at.desc())
            .limit(limit)
        )
        matches = [self._to_entity(row) for row in self._session.scalars(statement).all()]
        if matches:
            return matches
        # Token fallback for Chinese / multi-word queries.
        tokens = [token for token in query.replace("，", " ").replace(",", " ").split() if token]
        found: dict[UUID, BusinessObject] = {}
        for token in tokens:
            for item in self.list_objects(q=token):
                found[item.id] = item
                if len(found) >= limit:
                    return list(found.values())
        return list(found.values())

    def _to_entity(self, model: BusinessObjectModel) -> BusinessObject:
        return BusinessObject(
            id=model.id,
            object_type=model.object_type,
            name=model.name,
            data=model.data or {},
            source_system=model.source_system,
            source_id=model.source_id,
            owner_id=model.owner_id,
            organization_id=model.organization_id,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
