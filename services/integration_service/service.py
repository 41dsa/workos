from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from adapters.crm.mock import MockCrmAdapter
from adapters.erp.mock import MockErpAdapter
from adapters.oa.mock import MockOaAdapter
from apps.api.app.common.exceptions import NotFoundError, ValidationFailedError
from domain.integration.entities import Integration
from infrastructure.db.models.business import IntegrationModel
from services.business_object_service.service import BusinessObjectService


class IntegrationService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._business = BusinessObjectService(session)
        self._adapters = {
            "mock-erp": MockErpAdapter(),
            "mock-crm": MockCrmAdapter(),
            "mock-oa": MockOaAdapter(),
            "erp": MockErpAdapter(),
            "crm": MockCrmAdapter(),
            "oa": MockOaAdapter(),
        }

    def list_integrations(self) -> list[Integration]:
        rows = list(
            self._session.scalars(select(IntegrationModel).order_by(IntegrationModel.name.asc())).all()
        )
        return [self._to_entity(row) for row in rows]

    def get_integration(self, integration_id: UUID) -> Integration:
        model = self._require(integration_id)
        return self._to_entity(model)

    def create_integration(
        self,
        *,
        name: str,
        type: str,
        provider: str,
        config: dict[str, Any] | None = None,
        credential_id: UUID | None = None,
        status: str = "disconnected",
    ) -> Integration:
        model = IntegrationModel(
            id=uuid4(),
            name=name,
            type=type,
            provider=provider,
            config=config or {},
            credential_id=credential_id,
            status=status,
        )
        self._session.add(model)
        self._session.commit()
        self._session.refresh(model)
        return self._to_entity(model)

    def update_integration(
        self,
        integration_id: UUID,
        *,
        name: str | None = None,
        config: dict[str, Any] | None = None,
        status: str | None = None,
        credential_id: UUID | None = None,
    ) -> Integration:
        model = self._require(integration_id)
        if name is not None:
            model.name = name
        if config is not None:
            model.config = config
        if status is not None:
            model.status = status
        if credential_id is not None:
            model.credential_id = credential_id
        self._session.commit()
        self._session.refresh(model)
        return self._to_entity(model)

    def test_connection(self, integration_id: UUID) -> dict[str, Any]:
        model = self._require(integration_id)
        adapter = self._adapter_for(model.provider)
        result = adapter.health_check(model.config or {})
        if result.get("healthy"):
            model.status = "connected"
            self._session.commit()
        return {
            "integration_id": str(model.id),
            "provider": model.provider,
            **result,
        }

    def sync(self, integration_id: UUID, *, organization_id: UUID | None = None) -> dict[str, Any]:
        model = self._require(integration_id)
        adapter = self._adapter_for(model.provider)
        objects = adapter.fetch_objects(model.config or {})
        upserted = 0
        for item in objects:
            self._business.upsert(
                object_type=str(item["object_type"]),
                name=item.get("name"),
                data=item.get("data") or {},
                source_system=model.provider,
                source_id=str(item.get("source_id")),
                organization_id=organization_id,
            )
            upserted += 1
        model.status = "connected"
        model.last_sync_at = datetime.now(UTC)
        from services.audit_service.service import AuditService

        AuditService(self._session).write(
            actor_type="system",
            action="integration.sync",
            resource_type="integration",
            resource_id=model.id,
            after_data={"provider": model.provider, "upserted": upserted},
        )
        self._session.commit()
        return {
            "integration_id": str(model.id),
            "provider": model.provider,
            "upserted": upserted,
            "last_sync_at": model.last_sync_at.isoformat(),
        }

    def disconnect(self, integration_id: UUID) -> Integration:
        model = self._require(integration_id)
        model.status = "disconnected"
        self._session.commit()
        self._session.refresh(model)
        return self._to_entity(model)

    def _adapter_for(self, provider: str):
        adapter = self._adapters.get(provider)
        if adapter is None:
            raise ValidationFailedError(f"不支持的 Integration provider: {provider}")
        return adapter

    def _require(self, integration_id: UUID) -> IntegrationModel:
        model = self._session.get(IntegrationModel, integration_id)
        if model is None:
            raise NotFoundError("Integration 不存在")
        return model

    def _to_entity(self, model: IntegrationModel) -> Integration:
        return Integration(
            id=model.id,
            name=model.name,
            type=model.type,
            provider=model.provider,
            status=model.status,
            config=model.config or {},
            credential_id=model.credential_id,
            last_sync_at=model.last_sync_at,
            created_at=model.created_at,
        )
