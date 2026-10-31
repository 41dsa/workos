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


def extract_reply_from_outputs(outputs: dict[str, Any]) -> str | None:
    if isinstance(outputs.get("reply"), str) and outputs["reply"].strip():
        return outputs["reply"].strip()
    text = outputs.get("text")
    if isinstance(text, str) and text.strip():
        try:
            import json

            parsed = json.loads(text)
            if isinstance(parsed, dict) and isinstance(parsed.get("reply"), str):
                return parsed["reply"].strip()
        except Exception:  # noqa: BLE001
            return None
    return None


class DifyRuntimeAdapter:
    """Dify Runtime Adapter — connection + workflow execute. Not a workflow editor."""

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
        base = self._base_url(runtime_config)
        if not base:
            return {
                "healthy": False,
                "provider": self.provider,
                "message": "未配置 Dify 地址；请在连接页填写你的 Dify Base URL",
            }
        url = f"{base}{self.health_path}"
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(url, headers=self._headers(runtime_config))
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
                "message": (
                    f"无法连接你填写的 Dify 地址 {base}：{exc}。"
                    "请确认该地址对运行 WorkOS API 的环境可达（系统不会改写你输入的地址）。"
                ),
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
                    "message": "Dify 地址未配置，请在连接页填写你的 Dify Base URL",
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
