from uuid import uuid4

import pytest

from adapters.runtime.mock import MockRuntimeAdapter
from adapters.runtime.protocol import RuntimeConfig
from services.runtime_gateway.gateway import RuntimeGateway


@pytest.mark.asyncio
async def test_mock_runtime_execute() -> None:
    adapter = MockRuntimeAdapter()
    config = RuntimeConfig(
        runtime_id=str(uuid4()),
        provider="custom",
        endpoint="mock://runtime",
        capabilities=["plan"],
    )
    result = await adapter.execute(
        config,
        {"query": "处理 ACME 500台 X100 询盘"},
        {"agent_code": "sales-agent"},
    )
    assert result.status == "success"
    assert result.provider == "mock"
    assert "CRM.getCustomer" in result.output.get("recommended_tools", [])


@pytest.mark.asyncio
async def test_mock_runtime_health() -> None:
    adapter = MockRuntimeAdapter()
    config = RuntimeConfig(runtime_id=str(uuid4()), provider="custom", endpoint="mock://runtime")
    health = await adapter.health_check(config)
    assert health["healthy"] is True


def test_gateway_adapter_registry_keys() -> None:
    # Session is unused for registry inspection; construct with a stub object.
    class _StubSession:
        pass

    gateway = RuntimeGateway(_StubSession())  # type: ignore[arg-type]
    assert set(gateway._adapters.keys()) >= {
        "mock",
        "custom",
        "dify",
        "coze",
        "n8n",
        "langgraph",
    }
