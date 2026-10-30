from __future__ import annotations

from collections.abc import AsyncIterator
from time import perf_counter
from typing import Any
from urllib.parse import urlparse, urlunparse

import httpx

from adapters.runtime.protocol import RuntimeConfig, RuntimeResult


def normalize_dify_base_url(endpoint: str | None) -> str | None:
    """Accept base URL or full workflow URL; return scheme://host[:port]."""
    if not endpoint:
        return None
    raw = endpoint.strip().rstrip("/")
    if not raw:
        return None
    # Common paste: http://localhost/v1/workflows/run
    for suffix in (
        "/v1/workflows/run",
        "/v1/chat-messages",
        "/v1/completion-messages",
        "/v1/parameters",
        "/v1",
    ):
        if raw.endswith(suffix):
            raw = raw[: -len(suffix)]
            break
    parsed = urlparse(raw if "://" in raw else f"http://{raw}")
    if not parsed.scheme or not parsed.netloc:
        return raw.rstrip("/") or None
    return urlunparse((parsed.scheme, parsed.netloc, "", "", "", "")).rstrip("/")


class DifyRuntimeAdapter:
    """Dify Workflow / App runtime — real HTTP, not Mock.

    Default execute path matches:
      POST {base}/v1/workflows/run
      Authorization: Bearer {api_key}
      {"inputs": {...}, "response_mode": "blocking", "user": "..."}
    """

    provider = "dify"
    workflow_path = "/v1/workflows/run"
    health_path = "/v1/parameters"

    def _headers(self, runtime_config: RuntimeConfig) -> dict[str, str]:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        api_key = runtime_config.auth_config.get("api_key") or runtime_config.auth_config.get(
            "token"
        )
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return headers

    def _base_url(self, runtime_config: RuntimeConfig) -> str | None:
        return normalize_dify_base_url(runtime_config.endpoint)

    def _build_inputs(
        self, input_data: dict[str, Any], context: dict[str, Any]
    ) -> dict[str, Any]:
        if isinstance(input_data.get("inputs"), dict):
            inputs = dict(input_data["inputs"])
        else:
            inputs = {
                key: value
                for key, value in input_data.items()
                if key not in {"inputs", "response_mode", "user"}
            }
        task_input = input_data.get("task_input")
        if isinstance(task_input, dict):
            for key, value in task_input.items():
                inputs.setdefault(key, value)
        # Dify workflow variable nodes often expect string/number values
        if "query" in inputs and "query" not in (input_data.get("inputs") or {}):
            pass
        if context.get("agent_code") and "agent_code" not in inputs:
            inputs.setdefault("agent_code", context["agent_code"])
        return inputs

    async def health_check(self, runtime_config: RuntimeConfig) -> dict[str, Any]:
        base = self._base_url(runtime_config)
        if not base:
            return {
                "healthy": False,
                "provider": self.provider,
                "message": "endpoint 未配置；请填 Dify Base URL，如 http://localhost",
            }
        url = f"{base}{self.health_path}"
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(url, headers=self._headers(runtime_config))
            # 401/403 也说明服务可达，仅鉴权失败
            reachable = response.status_code < 500
            return {
                "healthy": reachable and response.status_code < 400,
                "provider": self.provider,
                "status_code": response.status_code,
                "endpoint": url,
                "base_url": base,
                "message": None
                if response.status_code < 400
                else f"HTTP {response.status_code}（请检查 API Key 是否为 Workflow 应用密钥）",
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "healthy": False,
                "provider": self.provider,
                "endpoint": url,
                "base_url": base,
                "message": str(exc),
            }

    async def execute(
        self,
        runtime_config: RuntimeConfig,
        input_data: dict[str, Any],
        context: dict[str, Any],
    ) -> RuntimeResult:
        base = self._base_url(runtime_config)
        if not base:
            return RuntimeResult(
                status="error",
                provider=self.provider,
                error={
                    "code": "RUNTIME_NOT_CONFIGURED",
                    "message": "Dify endpoint 未配置，请填 http://localhost 这类 Base URL",
                },
            )

        # Sync TaskEngine 路径使用 blocking；streaming 需单独消费 SSE
        response_mode = (
            input_data.get("response_mode")
            or runtime_config.auth_config.get("response_mode")
            or "blocking"
        )
        if response_mode == "streaming":
            response_mode = "blocking"

        user = (
            input_data.get("user")
            or context.get("user_id")
            or context.get("user")
            or runtime_config.auth_config.get("user")
            or "workos"
        )
        payload = {
            "inputs": self._build_inputs(input_data, context),
            "response_mode": response_mode,
            "user": str(user),
        }
        url = f"{base}{self.workflow_path}"
        started = perf_counter()
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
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
                        "url": url,
                    },
                )
            data = response.json() if response.content else {}
            if not isinstance(data, dict):
                data = {"data": data}
            run_data = data.get("data") if isinstance(data.get("data"), dict) else {}
            status = str(run_data.get("status") or data.get("status") or "success")
            if status in {"failed", "error", "stopped"}:
                return RuntimeResult(
                    status="error",
                    provider=self.provider,
                    duration_ms=duration_ms,
                    output=data,
                    error={
                        "code": "DIFY_WORKFLOW_FAILED",
                        "message": run_data.get("error") or status,
                    },
                    raw=data,
                )
            return RuntimeResult(
                status="success",
                provider=self.provider,
                duration_ms=duration_ms,
                output={
                    "runtime": "dify",
                    "workflow_run_id": data.get("workflow_run_id") or run_data.get("id"),
                    "task_id": data.get("task_id"),
                    "outputs": run_data.get("outputs") or data.get("outputs") or {},
                    "inputs": payload["inputs"],
                    "raw_status": status,
                },
                raw=data,
            )
        except Exception as exc:  # noqa: BLE001
            return RuntimeResult(
                status="error",
                provider=self.provider,
                duration_ms=int((perf_counter() - started) * 1000),
                error={"code": "RUNTIME_REQUEST_FAILED", "message": str(exc), "url": url},
            )

    async def stream(
        self,
        runtime_config: RuntimeConfig,
        input_data: dict[str, Any],
        context: dict[str, Any],
    ) -> AsyncIterator[dict[str, Any]]:
        # 当前统一走 blocking execute；后续可解析 SSE event: workflow_finished
        result = await self.execute(runtime_config, input_data, context)
        yield {
            "event": "runtime.completed",
            "provider": self.provider,
            "status": result.status,
            "output": result.output,
            "error": result.error,
        }

    async def cancel(self, runtime_config: RuntimeConfig, execution_ref: str) -> bool:
        base = self._base_url(runtime_config)
        if not base or not execution_ref:
            return False
        url = f"{base}/v1/workflows/tasks/{execution_ref}/stop"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    url,
                    headers=self._headers(runtime_config),
                    json={"user": runtime_config.auth_config.get("user") or "workos"},
                )
            return response.status_code < 400
        except Exception:  # noqa: BLE001
            return False
