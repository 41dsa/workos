from __future__ import annotations

from collections.abc import AsyncIterator
from time import perf_counter
from typing import Any
from urllib.parse import urlparse, urlunparse

import httpx

from adapters.runtime.host_url import rewrite_localhost_for_container
from adapters.runtime.protocol import RuntimeConfig, RuntimeResult


def resolve_dify_request_url(endpoint: str | None) -> str | None:
    """Use the configured endpoint exactly as entered (trim only). No path rewriting."""
    if not endpoint:
        return None
    raw = endpoint.strip()
    if not raw:
        return None
    if "://" not in raw:
        raw = f"http://{raw}"
    return raw.rstrip("/") or None


def outbound_dify_url(endpoint: str | None) -> tuple[str | None, str | None]:
    """Return (configured_url, outbound_url). Outbound may map localhost→Docker host gateway."""
    configured = resolve_dify_request_url(endpoint)
    if not configured:
        return None, None
    outbound = rewrite_localhost_for_container(configured)
    return configured, outbound


def dify_origin(endpoint: str | None) -> str | None:
    """scheme://host[:port] for secondary paths like cancel."""
    _, url = outbound_dify_url(endpoint)
    if not url:
        return None
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return None
    return urlunparse((parsed.scheme, parsed.netloc, "", "", "", "")).rstrip("/")


def extract_reply_from_outputs(outputs: dict[str, Any]) -> str | None:
    """Pick reply text from Dify workflow outputs (variable names vary by workflow)."""
    preferred_keys = ("reply", "text", "answer", "result", "output", "message", "content")
    for key in preferred_keys:
        value = outputs.get(key)
        if isinstance(value, str) and value.strip():
            stripped = value.strip()
            if key == "text":
                try:
                    import json

                    parsed = json.loads(stripped)
                    if isinstance(parsed, dict):
                        nested = extract_reply_from_outputs(parsed)
                        if nested:
                            return nested
                except Exception:  # noqa: BLE001
                    pass
            return stripped
    for value in outputs.values():
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, dict):
            nested = extract_reply_from_outputs(value)
            if nested:
                return nested
    return None


class DifyRuntimeAdapter:
    """Dify Runtime Adapter — connection + workflow execute. Not a workflow editor."""

    provider = "dify"

    def _headers(self, runtime_config: RuntimeConfig) -> dict[str, str]:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        api_key = runtime_config.auth_config.get("api_key") or runtime_config.auth_config.get(
            "token"
        )
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return headers

    def _build_inputs(
        self, input_data: dict[str, Any], context: dict[str, Any]
    ) -> dict[str, Any]:
        if isinstance(input_data.get("inputs"), dict):
            return dict(input_data["inputs"])

        inputs: dict[str, Any] = {
            key: value
            for key, value in input_data.items()
            if key not in {"inputs", "response_mode", "user", "task_input", "resource"}
        }
        task_input = input_data.get("task_input")
        if isinstance(task_input, dict):
            for key, value in task_input.items():
                inputs.setdefault(key, value)
        if context.get("agent_code") and "agent_code" not in inputs:
            inputs.setdefault("agent_code", context["agent_code"])
        return inputs

    async def health_check(self, runtime_config: RuntimeConfig) -> dict[str, Any]:
        configured, url = outbound_dify_url(runtime_config.endpoint)
        if not url:
            return {
                "healthy": False,
                "provider": self.provider,
                "message": "未配置 Dify 工作流 API 地址；请在连接页填写完整地址",
            }
        try:
            # Probe the configured path. Workflow run is usually POST-only;
            # 401/403/405 still mean the address is reachable.
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(url, headers=self._headers(runtime_config))
            reachable = response.status_code < 500
            auth_or_method = response.status_code in {401, 403, 405}
            healthy = reachable and (response.status_code < 400 or auth_or_method)
            message = None
            if not healthy:
                message = f"HTTP {response.status_code}（请检查地址与 API Key）"
            elif auth_or_method:
                message = (
                    f"已连通（HTTP {response.status_code}；"
                    "工作流接口多为 POST，GET 探测属正常）"
                )
            result: dict[str, Any] = {
                "healthy": healthy,
                "provider": self.provider,
                "status_code": response.status_code,
                "endpoint": configured,
                "request_url": url,
                "message": message,
            }
            return result
        except Exception as exc:  # noqa: BLE001
            return {
                "healthy": False,
                "provider": self.provider,
                "endpoint": configured,
                "request_url": url,
                "message": f"无法连接 {url}：{exc}",
            }

    async def execute(
        self,
        runtime_config: RuntimeConfig,
        input_data: dict[str, Any],
        context: dict[str, Any],
    ) -> RuntimeResult:
        configured, url = outbound_dify_url(runtime_config.endpoint)
        if not url:
            return RuntimeResult(
                status="error",
                provider=self.provider,
                error={
                    "code": "RUNTIME_NOT_CONFIGURED",
                    "message": "Dify 工作流 API 地址未配置，请在连接页填写完整地址",
                },
            )

        provider_cfg = dict(runtime_config.extra or {})
        provider_cfg.update(runtime_config.auth_config or {})
        response_mode = (
            input_data.get("response_mode")
            or provider_cfg.get("response_mode")
            or provider_cfg.get("streaming") and "streaming"
            or "blocking"
        )
        if response_mode == "streaming" or response_mode is True:
            response_mode = "blocking"

        user = (
            input_data.get("user")
            or context.get("user_id")
            or context.get("user")
            or provider_cfg.get("user")
            or "workos"
        )
        payload = {
            "inputs": self._build_inputs(input_data, context),
            "response_mode": response_mode,
            "user": str(user),
        }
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
                        "configured_url": configured,
                    },
                )
            data = response.json() if response.content else {}
            if not isinstance(data, dict):
                data = {"data": data}
            run_data = data.get("data") if isinstance(data.get("data"), dict) else {}
            status = str(run_data.get("status") or data.get("status") or "success")
            outputs = run_data.get("outputs") or data.get("outputs") or {}
            if not isinstance(outputs, dict):
                outputs = {"value": outputs}
            provider_ref = {
                "workflow_run_id": data.get("workflow_run_id") or run_data.get("id"),
                "dify_task_id": data.get("task_id"),
            }
            reply = extract_reply_from_outputs(outputs)
            normalized_output = {
                "reply": reply,
                "outputs": outputs,
                "inputs": payload["inputs"],
                "raw_status": status,
            }
            if status in {"failed", "error", "stopped"}:
                return RuntimeResult(
                    status="error",
                    provider=self.provider,
                    duration_ms=duration_ms,
                    output=normalized_output,
                    error={
                        "code": "DIFY_WORKFLOW_FAILED",
                        "message": run_data.get("error") or status,
                    },
                    raw=data,
                    provider_ref=provider_ref,
                )
            return RuntimeResult(
                status="success",
                provider=self.provider,
                duration_ms=duration_ms,
                output=normalized_output,
                raw=data,
                provider_ref=provider_ref,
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
        result = await self.execute(runtime_config, input_data, context)
        yield {
            "event": "runtime.completed",
            "provider": self.provider,
            "status": result.status,
            "output": result.output,
            "error": result.error,
            "provider_ref": result.provider_ref,
        }

    async def cancel(self, runtime_config: RuntimeConfig, execution_ref: str) -> bool:
        origin = dify_origin(runtime_config.endpoint)
        if not origin or not execution_ref:
            return False
        url = f"{origin}/v1/workflows/tasks/{execution_ref}/stop"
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
