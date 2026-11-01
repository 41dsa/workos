from __future__ import annotations

from collections.abc import AsyncIterator
from time import perf_counter
from typing import Any

import httpx

from adapters.runtime.protocol import RuntimeConfig, RuntimeResult

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-flash"


class DeepSeekRuntimeAdapter:
    """OpenAI-compatible Chat Completions for DeepSeek (real LLM)."""

    provider = "deepseek"

    def _base_url(self, runtime_config: RuntimeConfig) -> str:
        endpoint = (runtime_config.endpoint or "").strip().rstrip("/")
        return endpoint or DEFAULT_BASE_URL

    def _api_key(self, runtime_config: RuntimeConfig) -> str:
        return str(
            runtime_config.auth_config.get("api_key")
            or runtime_config.auth_config.get("token")
            or ""
        ).strip()

    def _model(self, runtime_config: RuntimeConfig) -> str:
        return str(
            runtime_config.extra.get("model")
            or runtime_config.auth_config.get("model")
            or DEFAULT_MODEL
        ).strip() or DEFAULT_MODEL

    def _headers(self, runtime_config: RuntimeConfig) -> dict[str, str]:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        api_key = self._api_key(runtime_config)
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return headers

    def _build_messages(
        self,
        input_data: dict[str, Any],
        context: dict[str, Any],
    ) -> list[dict[str, str]]:
        inputs = input_data.get("inputs") if isinstance(input_data.get("inputs"), dict) else {}
        prompt = str(
            inputs.get("draft_prompt")
            or input_data.get("text")
            or input_data.get("query")
            or inputs.get("query")
            or inputs.get("user_message")
            or ""
        ).strip()
        runtime_system = context.get("system_prompt") or inputs.get("system_prompt")
        system = str(
            runtime_system
            or (
                "你是企业客服助手。根据给定的客户、订单、物流与工单信息起草正式、礼貌的客户回复；"
                "不要编造未提供的事实；输出纯回复正文，不要标题或 markdown 围栏。"
            )
        )
        messages: list[dict[str, str]] = [{"role": "system", "content": system}]
        if prompt:
            messages.append({"role": "user", "content": prompt})
        else:
            messages.append({"role": "user", "content": "请起草一段简短的客服回复。"})
        return messages

    async def health_check(self, runtime_config: RuntimeConfig) -> dict[str, Any]:
        api_key = self._api_key(runtime_config)
        base = self._base_url(runtime_config)
        if not api_key:
            return {
                "healthy": False,
                "provider": self.provider,
                "endpoint": base,
                "message": "未配置 DeepSeek API Key（DEEPSEEK_API_KEY 或运行时凭证）",
            }
        url = f"{base}/models"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, headers=self._headers(runtime_config))
            healthy = response.status_code < 500
            return {
                "healthy": healthy and response.status_code < 400,
                "provider": self.provider,
                "status_code": response.status_code,
                "endpoint": base,
                "request_url": url,
                "message": None if response.status_code < 400 else response.text[:300],
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "healthy": False,
                "provider": self.provider,
                "endpoint": base,
                "message": str(exc),
            }

    async def execute(
        self,
        runtime_config: RuntimeConfig,
        input_data: dict[str, Any],
        context: dict[str, Any],
    ) -> RuntimeResult:
        api_key = self._api_key(runtime_config)
        base = self._base_url(runtime_config)
        model = self._model(runtime_config)
        if not api_key:
            return RuntimeResult(
                status="error",
                provider=self.provider,
                error={
                    "code": "RUNTIME_NOT_CONFIGURED",
                    "message": "DeepSeek API Key 未配置；请在 .env 设置 DEEPSEEK_API_KEY 或在运行时页填写凭证",
                },
            )

        url = f"{base}/chat/completions"
        messages = self._build_messages(input_data, context)
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "temperature": float(runtime_config.extra.get("temperature") or 0.3),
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
                    },
                    raw={"status_code": response.status_code},
                )
            data = response.json() if response.content else {}
            choices = data.get("choices") if isinstance(data, dict) else None
            reply = ""
            if isinstance(choices, list) and choices:
                message = choices[0].get("message") if isinstance(choices[0], dict) else None
                if isinstance(message, dict):
                    reply = str(message.get("content") or "").strip()
            usage = data.get("usage") if isinstance(data, dict) else None
            return RuntimeResult(
                status="success" if reply else "error",
                provider=self.provider,
                duration_ms=duration_ms,
                output={
                    "reply": reply,
                    "model": model,
                    "usage": usage if isinstance(usage, dict) else {},
                    "provider": self.provider,
                },
                error=(
                    None
                    if reply
                    else {"code": "EMPTY_REPLY", "message": "DeepSeek 未返回正文"}
                ),
                raw=data if isinstance(data, dict) else {},
                provider_ref={
                    "model": model,
                    "id": data.get("id") if isinstance(data, dict) else None,
                },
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
        yield {"event": "runtime.started", "provider": self.provider}
        yield {"event": "runtime.completed", "output": result.output, "error": result.error}

    async def cancel(self, runtime_config: RuntimeConfig, execution_ref: str) -> bool:
        return False
