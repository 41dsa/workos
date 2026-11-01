from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from adapters.runtime import (
    CozeRuntimeAdapter,
    CustomRuntimeAdapter,
    DeepSeekRuntimeAdapter,
    DifyRuntimeAdapter,
    LangGraphRuntimeAdapter,
    MockRuntimeAdapter,
    N8nRuntimeAdapter,
    RuntimeConfig,
    RuntimeResult,
)
from apps.api.app.common.exceptions import NotFoundError, ValidationFailedError
from domain.runtime.entities import RuntimeExecution, RuntimeResource
from infrastructure.db.models.runtime import (
    RuntimeExecutionModel,
    RuntimeModel,
    RuntimeResourceModel,
)


def _to_resource(model: RuntimeResourceModel) -> RuntimeResource:
    return RuntimeResource(
        id=model.id,
        runtime_id=model.runtime_id,
        resource_type=model.resource_type,
        resource_id=model.resource_id,
        name=model.name,
        version=model.version,
        input_schema=model.input_schema or {},
        output_schema=model.output_schema or {},
        status=model.status,
        metadata=model.metadata_ or {},
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def _to_execution(model: RuntimeExecutionModel) -> RuntimeExecution:
    return RuntimeExecution(
        id=model.id,
        runtime_id=model.runtime_id,
        resource_id=model.resource_id,
        status=model.status,
        provider=model.provider,
        input=model.input,
        output=model.output,
        error=model.error,
        provider_ref=model.provider_ref or {},
        duration_ms=model.duration_ms,
        created_at=model.created_at,
        completed_at=model.completed_at,
    )


class RuntimeGateway:
    """Unified entry for AI runtimes. Business code must never call providers directly."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._adapters = {
            "custom": CustomRuntimeAdapter(),
            "mock": MockRuntimeAdapter(),
            "dify": DifyRuntimeAdapter(),
            "deepseek": DeepSeekRuntimeAdapter(),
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

    def update_runtime(
        self,
        runtime_id: UUID,
        *,
        endpoint: str | None = None,
        api_key: str | None = None,
        status: str | None = None,
        name: str | None = None,
        config: dict[str, Any] | None = None,
        fields_set: set[str] | None = None,
    ) -> RuntimeModel:
        model = self.get_runtime(runtime_id)
        changed = fields_set or set()

        if "name" in changed and name is not None:
            model.name = name
        if "endpoint" in changed:
            cleaned = (endpoint or "").strip() or None
            model.endpoint = cleaned
        if "api_key" in changed:
            auth = dict(model.auth_config or {})
            key = (api_key or "").strip()
            if key:
                auth["api_key"] = key
            else:
                auth.pop("api_key", None)
                auth.pop("token", None)
            model.auth_config = auth
        if "config" in changed and config is not None:
            model.config = dict(config)
        if "status" in changed and status is not None:
            model.status = status
        elif "endpoint" in changed or "api_key" in changed:
            has_key = bool((model.auth_config or {}).get("api_key") or (model.auth_config or {}).get("token"))
            if model.endpoint or (model.provider == "deepseek" and has_key):
                model.status = "active"
            elif model.code != "mock-runtime":
                model.status = "disconnected"

        self._session.add(model)
        self._session.commit()
        self._session.refresh(model)
        return model

    def list_resources(self, runtime_id: UUID) -> list[RuntimeResource]:
        self.get_runtime(runtime_id)
        statement = (
            select(RuntimeResourceModel)
            .where(RuntimeResourceModel.runtime_id == runtime_id)
            .order_by(RuntimeResourceModel.name.asc())
        )
        return [_to_resource(item) for item in self._session.scalars(statement).all()]

    def get_resource(self, runtime_id: UUID, resource_id: UUID) -> RuntimeResource:
        model = self._session.get(RuntimeResourceModel, resource_id)
        if model is None or model.runtime_id != runtime_id:
            raise NotFoundError("Runtime Resource 不存在")
        return _to_resource(model)

    def create_resource(
        self,
        runtime_id: UUID,
        *,
        resource_type: str,
        resource_id: str,
        name: str,
        version: str | None = None,
        input_schema: dict | None = None,
        output_schema: dict | None = None,
        metadata: dict | None = None,
        status: str = "active",
    ) -> RuntimeResource:
        self.get_runtime(runtime_id)
        model = RuntimeResourceModel(
            id=uuid4(),
            runtime_id=runtime_id,
            resource_type=resource_type,
            resource_id=resource_id,
            name=name,
            version=version,
            input_schema=input_schema or {},
            output_schema=output_schema or {},
            metadata_=metadata or {},
            status=status,
        )
        self._session.add(model)
        self._session.commit()
        self._session.refresh(model)
        return _to_resource(model)

    def update_resource(
        self,
        runtime_id: UUID,
        resource_uuid: UUID,
        updates: dict[str, Any],
    ) -> RuntimeResource:
        model = self._session.get(RuntimeResourceModel, resource_uuid)
        if model is None or model.runtime_id != runtime_id:
            raise NotFoundError("Runtime Resource 不存在")
        if "name" in updates and updates["name"] is not None:
            model.name = updates["name"]
        if "version" in updates:
            model.version = updates["version"]
        if "input_schema" in updates and updates["input_schema"] is not None:
            model.input_schema = updates["input_schema"]
        if "output_schema" in updates and updates["output_schema"] is not None:
            model.output_schema = updates["output_schema"]
        if "metadata" in updates and updates["metadata"] is not None:
            model.metadata_ = updates["metadata"]
        if "status" in updates and updates["status"] is not None:
            model.status = updates["status"]
        if "resource_id" in updates and updates["resource_id"] is not None:
            model.resource_id = updates["resource_id"]
        if "resource_type" in updates and updates["resource_type"] is not None:
            model.resource_type = updates["resource_type"]
        self._session.add(model)
        self._session.commit()
        self._session.refresh(model)
        return _to_resource(model)

    def list_executions(self, runtime_id: UUID, *, limit: int = 20) -> list[RuntimeExecution]:
        self.get_runtime(runtime_id)
        statement = (
            select(RuntimeExecutionModel)
            .where(RuntimeExecutionModel.runtime_id == runtime_id)
            .order_by(RuntimeExecutionModel.created_at.desc())
            .limit(limit)
        )
        return [_to_execution(item) for item in self._session.scalars(statement).all()]

    def execution_stats(self, runtime_id: UUID) -> dict[str, Any]:
        executions = self.list_executions(runtime_id, limit=100)
        if not executions:
            return {
                "count": 0,
                "success_count": 0,
                "error_count": 0,
                "avg_latency_ms": None,
                "last_status": None,
            }
        success = [item for item in executions if item.status == "success"]
        errors = [item for item in executions if item.status != "success"]
        latencies = [item.duration_ms for item in executions if item.duration_ms is not None]
        return {
            "count": len(executions),
            "success_count": len(success),
            "error_count": len(errors),
            "avg_latency_ms": int(sum(latencies) / len(latencies)) if latencies else None,
            "last_status": executions[0].status,
        }

    def _default_resource(self, runtime_id: UUID) -> RuntimeResourceModel | None:
        statement = (
            select(RuntimeResourceModel)
            .where(
                RuntimeResourceModel.runtime_id == runtime_id,
                RuntimeResourceModel.status == "active",
            )
            .order_by(RuntimeResourceModel.created_at.asc())
        )
        return self._session.scalars(statement).first()

    def _config_from_model(
        self,
        model: RuntimeModel,
        *,
        resource: RuntimeResourceModel | None = None,
    ) -> RuntimeConfig:
        extra = dict(model.config or {})
        auth = dict(model.auth_config or {})
        endpoint = model.endpoint
        # DeepSeek: prefer Runtime 凭证，否则回落环境变量（密钥稍后可只写 .env）
        if model.provider == "deepseek":
            from infrastructure.config.settings import get_settings

            settings = get_settings()
            if not (auth.get("api_key") or auth.get("token")) and settings.deepseek_api_key:
                auth["api_key"] = settings.deepseek_api_key.strip()
            if not (endpoint or "").strip():
                endpoint = (settings.deepseek_base_url or "https://api.deepseek.com").rstrip("/")
            if not extra.get("model"):
                extra["model"] = settings.deepseek_model or "deepseek-flash"
        if resource is not None:
            meta = dict(resource.metadata_ or {})
            extra["resource_type"] = resource.resource_type
            extra["resource_external_id"] = resource.resource_id
            # Per-resource provider config (do not put secrets into extra for logs)
            for key in ("bot_id", "workflow_id", "app_id", "graph_id", "assistant_id", "streaming"):
                if key in meta and meta[key] is not None:
                    extra[key] = meta[key]
            # Each Dify/Coze app can have its own API Key — Resource overrides Runtime
            resource_key = meta.get("api_key") or meta.get("token")
            if isinstance(resource_key, str) and resource_key.strip():
                auth["api_key"] = resource_key.strip()
            resource_endpoint = meta.get("endpoint")
            if isinstance(resource_endpoint, str) and resource_endpoint.strip():
                endpoint = resource_endpoint.strip()
            # Strip secrets from metadata copy used in context
            safe_meta = {k: v for k, v in meta.items() if k not in {"api_key", "token"}}
            extra["resource_metadata"] = safe_meta
        return RuntimeConfig(
            runtime_id=str(model.id),
            provider=model.provider,
            endpoint=endpoint,
            auth_config=auth,
            capabilities=list(model.capabilities or []),
            extra=extra,
        )

    def _adapter_for(self, provider: str, endpoint: str | None = None):
        if provider == "custom" and (endpoint or "").startswith("mock://"):
            return self._adapters["mock"]
        return self._adapters.get(provider, self._adapters["custom"])

    async def health_check(self, runtime_id: UUID) -> dict[str, Any]:
        model = self.get_runtime(runtime_id)
        adapter = self._adapter_for(model.provider, model.endpoint)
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
        resource_id: UUID | None = None,
    ) -> RuntimeResult:
        model = self.get_runtime(runtime_id)
        if model.status != "active":
            # DeepSeek 允许仅靠 .env 密钥运行，无需先在 UI 点「启用」
            from infrastructure.config.settings import get_settings

            allow_env_deepseek = (
                model.provider == "deepseek" and bool(get_settings().deepseek_api_key.strip())
            )
            if not allow_env_deepseek:
                raise ValidationFailedError(f"Runtime 状态不可用: {model.status}")

        resource_model: RuntimeResourceModel | None = None
        if resource_id is not None:
            resource_model = self._session.get(RuntimeResourceModel, resource_id)
            if resource_model is None or resource_model.runtime_id != runtime_id:
                raise NotFoundError("Runtime Resource 不存在")
        else:
            resource_model = self._default_resource(runtime_id)

        execution = RuntimeExecutionModel(
            id=uuid4(),
            runtime_id=runtime_id,
            resource_id=resource_model.id if resource_model else None,
            status="running",
            provider=model.provider,
            input=input_data,
            provider_ref={},
        )
        self._session.add(execution)
        self._session.flush()

        adapter = self._adapter_for(model.provider, model.endpoint)
        ctx = dict(context or {})
        if resource_model is not None:
            ctx["resource_id"] = str(resource_model.id)
            ctx["resource_type"] = resource_model.resource_type
            ctx["resource_external_id"] = resource_model.resource_id

        result = await adapter.execute(
            self._config_from_model(model, resource=resource_model),
            input_data,
            ctx,
        )
        result.execution_id = str(execution.id)
        if not result.provider_ref and isinstance(result.output, dict):
            # Back-compat if adapter still put ids in output
            result.provider_ref = {
                key: result.output.get(key)
                for key in ("workflow_run_id", "dify_task_id", "task_id")
                if result.output.get(key)
            }
            if "task_id" in result.provider_ref:
                result.provider_ref["dify_task_id"] = result.provider_ref.pop("task_id")

        execution.status = result.status
        execution.output = result.output
        execution.error = result.error
        execution.provider_ref = result.provider_ref or {}
        execution.duration_ms = result.duration_ms
        execution.completed_at = datetime.now(timezone.utc)
        self._session.add(execution)
        self._session.commit()
        return result

    def execute_sync(
        self,
        runtime_id: UUID,
        *,
        input_data: dict[str, Any],
        context: dict[str, Any] | None = None,
        resource_id: UUID | None = None,
    ) -> RuntimeResult:
        return asyncio.run(
            self.execute(
                runtime_id,
                input_data=input_data,
                context=context,
                resource_id=resource_id,
            )
        )
