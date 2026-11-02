from __future__ import annotations

from collections.abc import AsyncIterator
from time import perf_counter
from typing import Any

import httpx

from adapters.runtime.protocol import RuntimeConfig, RuntimeResult

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-flash"
DEFAULT_API_PATH = "/responses"
DEFAULT_MAX_OUTPUT_TOKENS = 2048
DEFAULT_REASONING_EFFORT = "none"


class DeepSeekRuntimeAdapter:
    """DeepSeek Responses API (`POST /responses`) for real LLM calls."""

    provider = "deepseek"

    def _base_url(self, runtime_config: RuntimeConfig) -> str:
        endpoint = (runtime_config.endpoint or "").strip().rstrip("/")
        # Allow endpoint to already include /responses
        if endpoint.endswith("/responses"):
            return endpoint[: -len("/responses")]
        return endpoint or DEFAULT_BASE_URL

    def _api_path(self, runtime_config: RuntimeConfig) -> str:
        path = str(
            runtime_config.extra.get("api_path")
            or runtime_config.extra.get("path")
            or DEFAULT_API_PATH
        ).strip()
        if not path.startswith("/"):
            path = f"/{path}"
        return path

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

    def _max_output_tokens(self, runtime_config: RuntimeConfig) -> int:
        raw = runtime_config.extra.get("max_output_tokens")
        try:
            value = int(raw) if raw is not None else DEFAULT_MAX_OUTPUT_TOKENS
        except (TypeError, ValueError):
            value = DEFAULT_MAX_OUTPUT_TOKENS
        return max(16, value)

    def _reasoning_effort(self, runtime_config: RuntimeConfig) -> str:
        reasoning = runtime_config.extra.get("reasoning")
        nested_effort = (
            reasoning.get("effort") if isinstance(reasoning, dict) else None
        )
        effort = str(
            runtime_config.extra.get("reasoning_effort")
            or nested_effort
            or DEFAULT_REASONING_EFFORT
        ).strip()
        return effort or DEFAULT_REASONING_EFFORT

    def _headers(self, runtime_config: RuntimeConfig) -> dict[str, str]:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        api_key = self._api_key(runtime_config)
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return headers

    def _default_instructions(self, step_type: str) -> str:
        if step_type == "runtime_rag":
            return (
                "你是企业知识助手。仅依据用户问题与给定的知识摘录作答；"
                "归纳成简洁通顺的中文回答，可分点；不要编造摘录中没有的事实；"
                "若摘录不足请明确说明；不要输出 markdown 代码围栏。"
            )
        if step_type == "reasoning":
            return (
                "你是企业 AI 助手。先理解用户请求并归纳要点与约束；"
                "不要编造事实，不要输出最终长文方案。"
            )
        return (
            "你是企业 AI 助手。根据员工设定与用户请求给出清晰、可执行的回答；"
            "不要编造未提供的企业数据；输出纯正文，不要标题或 markdown 围栏。"
        )

    def _build_instructions_and_input(
        self,
        input_data: dict[str, Any],
        context: dict[str, Any],
    ) -> tuple[str, str]:
        inputs = input_data.get("inputs") if isinstance(input_data.get("inputs"), dict) else {}
        prompt = str(
            inputs.get("draft_prompt")
            or input_data.get("text")
            or input_data.get("query")
            or inputs.get("query")
            or inputs.get("user_message")
            or ""
        ).strip()
        step_type = str(context.get("step_type") or "")
        configured = str(
            context.get("system_prompt") or inputs.get("system_prompt") or ""
        ).strip()
        blocks: list[str] = []
        if configured:
            blocks.append(configured)
        else:
            blocks.append(self._default_instructions(step_type))

        identity_lines: list[str] = []
        agent_name = str(context.get("agent_name") or "").strip()
        agent_role = str(context.get("agent_role") or "").strip()
        agent_goal = str(context.get("agent_goal") or "").strip()
        if agent_name:
            identity_lines.append(f"名称：{agent_name}")
        if agent_role:
            identity_lines.append(f"角色：{agent_role}")
        if agent_goal:
            identity_lines.append(f"目标：{agent_goal}")
        if identity_lines:
            blocks.append("员工设定：\n" + "\n".join(identity_lines))

        # Keep task-type guardrails even when a custom system prompt is set.
        if configured and step_type in {"runtime_draft", "runtime_rag", "reasoning"}:
            blocks.append(self._default_instructions(step_type))

        instructions = "\n\n".join(block for block in blocks if block)
        user_input = prompt or "请起草一段简短的客服回复。"
        return instructions, user_input

    @staticmethod
    def _extract_reply(data: dict[str, Any]) -> str:
        # Convenience field used by OpenAI / DeepSeek SDKs.
        output_text = data.get("output_text")
        if isinstance(output_text, str) and output_text.strip():
            return output_text.strip()

        output_items = data.get("output")
        if not isinstance(output_items, list):
            return ""

        chunks: list[str] = []
        for item in output_items:
            if not isinstance(item, dict):
                continue
            if item.get("type") and item.get("type") != "message":
                continue
            content = item.get("content")
            if isinstance(content, str) and content.strip():
                chunks.append(content.strip())
                continue
            if not isinstance(content, list):
                continue
            for part in content:
                if not isinstance(part, dict):
                    continue
                if part.get("type") in {None, "output_text", "text"}:
                    text = part.get("text") or part.get("content")
                    if isinstance(text, str) and text.strip():
                        chunks.append(text.strip())
        return "\n".join(chunks).strip()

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
        # Lightweight auth probe against Responses API (same path as execute).
        url = f"{base}{self._api_path(runtime_config)}"
        probe = {
            "model": self._model(runtime_config),
            "input": "ping",
            "max_output_tokens": 16,
            "reasoning": {"effort": "none"},
            "stream": False,
        }
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    url,
                    headers=self._headers(runtime_config),
                    json=probe,
                )
            healthy = response.status_code < 400
            return {
                "healthy": healthy,
                "provider": self.provider,
                "status_code": response.status_code,
                "endpoint": base,
                "request_url": url,
                "message": None if healthy else response.text[:300],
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

        url = f"{base}{self._api_path(runtime_config)}"
        instructions, user_input = self._build_instructions_and_input(input_data, context)
        payload: dict[str, Any] = {
            "model": model,
            "instructions": instructions,
            "input": user_input,
            "max_output_tokens": self._max_output_tokens(runtime_config),
            "reasoning": {"effort": self._reasoning_effort(runtime_config)},
            "stream": False,
        }
        temperature = runtime_config.extra.get("temperature")
        if temperature is not None:
            try:
                payload["temperature"] = float(temperature)
            except (TypeError, ValueError):
                pass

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
            if not isinstance(data, dict):
                data = {}
            reply = self._extract_reply(data)
            usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
            status = data.get("status")
            ok = bool(reply) and status in {None, "completed"}
            from infrastructure.config.settings import get_settings
            from services.observability_service.llm_usage import attach_billing

            settings = get_settings()
            flat_in = settings.deepseek_price_input_per_1m
            flat_out = settings.deepseek_price_output_per_1m
            billing = attach_billing(
                provider=self.provider,
                model=model,
                usage_raw=usage,
                flat_input_per_1m=flat_in if flat_in > 0 else None,
                flat_output_per_1m=flat_out if flat_out > 0 else None,
            )
            return RuntimeResult(
                status="success" if ok else "error",
                provider=self.provider,
                duration_ms=duration_ms,
                output={
                    "reply": reply,
                    "model": model,
                    "provider": self.provider,
                    "api": "responses",
                    "response_status": status,
                    **billing,
                },
                error=(
                    None
                    if ok
                    else {
                        "code": "EMPTY_REPLY",
                        "message": data.get("error")
                        if isinstance(data.get("error"), str)
                        else (
                            (data.get("error") or {}).get("message")
                            if isinstance(data.get("error"), dict)
                            else "DeepSeek Responses 未返回正文"
                        ),
                    }
                ),
                raw=data,
                provider_ref={
                    "model": model,
                    "id": data.get("id"),
                    "api": "responses",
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
