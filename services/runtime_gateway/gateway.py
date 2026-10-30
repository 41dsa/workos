from __future__ import annotations

import asyncio
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from adapters.runtime import (
    CozeRuntimeAdapter,
    CustomRuntimeAdapter,
    DifyRuntimeAdapter,
    LangGraphRuntimeAdapter,
    MockRuntimeAdapter,
    N8nRuntimeAdapter,
    RuntimeConfig,
    RuntimeResult,
)
from apps.api.app.common.exceptions import NotFoundError, ValidationFailedError
from infrastructure.db.models.runtime import RuntimeModel


class RuntimeGateway:
    """Unified entry for all AI runtimes. Business code must call this, never providers directly."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._adapters = {
            "custom": CustomRuntimeAdapter(),
            "mock": MockRuntimeAdapter(),
            "dify": DifyRuntimeAdapter(),
            "coze": CozeRuntimeAdapter(),
            "n8n": N8nRuntimeAdapter(),
            "langgraph": LangGraphRuntimeAdapter(),
        }

    def list_runtimes(self) -> list[RuntimeModel]:
        statement = select(RuntimeModel).order_by(RuntimeModel.code.asc())
        return list(self._session.scalars(statement).all())

    def get_runtime(self, runtime_id: UUID) -> RuntimeModel:
        model = self._session.get(RuntimeModel, runtime_id)
        if model is None:
            raise NotFoundError("Runtime 不存在")
        return model

    def _config_from_model(self, model: RuntimeModel) -> RuntimeConfig:
        return RuntimeConfig(
            runtime_id=str(model.id),
            provider=model.provider,
            endpoint=model.endpoint,
            auth_config=model.auth_config or {},
            capabilities=list(model.capabilities or []),
        )

    def _adapter_for(self, provider: str):
        key = provider if provider in self._adapters else "custom"
        # Treat seeded mock-runtime (provider=custom) via Mock when endpoint is mock://
        return self._adapters[key]

    async def health_check(self, runtime_id: UUID) -> dict[str, Any]:
        model = self.get_runtime(runtime_id)
        adapter = self._adapter_for(model.provider)
        if model.provider == "custom" and (model.endpoint or "").startswith("mock://"):
            adapter = self._adapters["mock"]
        result = await adapter.health_check(self._config_from_model(model))
        return {
            "runtime_id": str(model.id),
            "code": model.code,
            "provider": model.provider,
            **result,
        }

    async def execute(
        self,
        runtime_id: UUID,
        *,
        input_data: dict[str, Any],
        context: dict[str, Any] | None = None,
    ) -> RuntimeResult:
        model = self.get_runtime(runtime_id)
        if model.status != "active":
            raise ValidationFailedError(f"Runtime 状态不可用: {model.status}")
        adapter = self._adapter_for(model.provider)
        if model.provider == "custom" and (model.endpoint or "").startswith("mock://"):
            adapter = self._adapters["mock"]
        return await adapter.execute(
            self._config_from_model(model),
            input_data,
            context or {},
        )

    def execute_sync(
        self,
        runtime_id: UUID,
        *,
        input_data: dict[str, Any],
        context: dict[str, Any] | None = None,
    ) -> RuntimeResult:
        return asyncio.run(self.execute(runtime_id, input_data=input_data, context=context))
