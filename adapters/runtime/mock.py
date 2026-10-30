from __future__ import annotations

from collections.abc import AsyncIterator
from time import perf_counter
from typing import Any
from uuid import uuid4

from adapters.runtime.protocol import RuntimeConfig, RuntimeResult


class MockRuntimeAdapter:
    """Fully runnable local runtime used when no external provider is configured."""

    provider = "mock"

    async def execute(
        self,
        runtime_config: RuntimeConfig,
        input_data: dict[str, Any],
        context: dict[str, Any],
    ) -> RuntimeResult:
        started = perf_counter()
        query = str(input_data.get("query") or input_data.get("text") or "")
        agent_code = context.get("agent_code")
        plan_hint = []
        if agent_code == "sales-agent" or "询盘" in query:
            plan_hint = [
                "CRM.getCustomer",
                "ERP.getProduct",
                "ERP.getInventory",
                "ERP.getPrice",
                "CRM.createOpportunity",
                "CRM.sendMessage",
            ]
        output = {
            "runtime": "mock",
            "execution_id": f"mock_{uuid4().hex[:12]}",
            "summary": "MockRuntime completed reasoning",
            "query": query,
            "recommended_tools": plan_hint,
            "message": "使用 MockRuntime 生成执行建议（未直连外部 LLM）",
        }
        return RuntimeResult(
            status="success",
            output=output,
            provider=self.provider,
            duration_ms=int((perf_counter() - started) * 1000),
            raw={"mock": True},
        )

    async def stream(
        self,
        runtime_config: RuntimeConfig,
        input_data: dict[str, Any],
        context: dict[str, Any],
    ) -> AsyncIterator[dict[str, Any]]:
        result = await self.execute(runtime_config, input_data, context)
        yield {"event": "runtime.started", "provider": self.provider}
        yield {"event": "runtime.completed", "output": result.output}

    async def cancel(self, runtime_config: RuntimeConfig, execution_ref: str) -> bool:
        return True

    async def health_check(self, runtime_config: RuntimeConfig) -> dict[str, Any]:
        return {
            "healthy": True,
            "provider": self.provider,
            "endpoint": runtime_config.endpoint or "mock://runtime",
            "message": "MockRuntime ready",
        }
