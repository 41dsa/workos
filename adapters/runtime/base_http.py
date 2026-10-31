from __future__ import annotations

from collections.abc import AsyncIterator
from time import perf_counter
from typing import Any

import httpx

from adapters.runtime.host_url import rewrite_localhost_for_container
from adapters.runtime.protocol import RuntimeConfig, RuntimeResult


class BaseHttpRuntimeAdapter:
    """Shared HTTP adapter skeleton for Dify / Coze / n8n / LangGraph."""

    provider: str = "custom"
    health_path: str = "/health"
    execute_path: str = "/execute"

    def _headers(self, runtime_config: RuntimeConfig) -> dict[str, str]:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        api_key = runtime_config.auth_config.get("api_key") or runtime_config.auth_config.get(
            "token"
        )
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return headers

    def _require_endpoint(self, runtime_config: RuntimeConfig) -> str | None:
        return runtime_config.endpoint

    async def health_check(self, runtime_config: RuntimeConfig) -> dict[str, Any]:
        endpoint = self._require_endpoint(runtime_config)
        if not endpoint:
            return {
                "healthy": False,
                "provider": self.provider,
                "message": "endpoint 未配置；Adapter 已就绪，等待连接",
            }
        configured = endpoint.rstrip("/") + self.health_path
        url = rewrite_localhost_for_container(configured)
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(url, headers=self._headers(runtime_config))
            return {
                "healthy": response.status_code < 500,
                "provider": self.provider,
                "status_code": response.status_code,
                "endpoint": configured,
                "request_url": url,
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "healthy": False,
                "provider": self.provider,
                "endpoint": configured,
                "request_url": url,
                "message": str(exc),
            }

    async def execute(
        self,
        runtime_config: RuntimeConfig,
        input_data: dict[str, Any],
        context: dict[str, Any],
    ) -> RuntimeResult:
        endpoint = self._require_endpoint(runtime_config)
        if not endpoint:
            return RuntimeResult(
                status="error",
                provider=self.provider,
                error={
                    "code": "RUNTIME_NOT_CONFIGURED",
                    "message": f"{self.provider} endpoint 未配置",
                },
            )

        url = rewrite_localhost_for_container(endpoint.rstrip("/") + self.execute_path)
        started = perf_counter()
        payload = {"input": input_data, "context": context}
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    url,
                    headers=self._headers(runtime_config),
                    json=payload,
                )
            duration_ms = int((perf_counter() - started) * 1000)
            if response.status_code >= 400:
                return RuntimeResult(
                    status="error",
                    provider=self.provider,
                    duration_ms=duration_ms,
                    error={
                        "code": "RUNTIME_HTTP_ERROR",
                        "status_code": response.status_code,
                        "body": response.text[:1000],
                    },
                )
            data = response.json() if response.content else {}
            return RuntimeResult(
                status="success",
                provider=self.provider,
                duration_ms=duration_ms,
                output=data if isinstance(data, dict) else {"data": data},
                raw=data if isinstance(data, dict) else {"data": data},
            )
        except Exception as exc:  # noqa: BLE001
            return RuntimeResult(
                status="error",
                provider=self.provider,
                duration_ms=int((perf_counter() - started) * 1000),
                error={"code": "RUNTIME_REQUEST_FAILED", "message": str(exc)},
            )

    async def stream(
        self,
        runtime_config: RuntimeConfig,
        input_data: dict[str, Any],
        context: dict[str, Any],
    ) -> AsyncIterator[dict[str, Any]]:
        result = await self.execute(runtime_config, input_data, context)
        yield {
            "event": "runtime.completed",
            "provider": self.provider,
            "status": result.status,
            "output": result.output,
            "error": result.error,
        }

    async def cancel(self, runtime_config: RuntimeConfig, execution_ref: str) -> bool:
        return False
