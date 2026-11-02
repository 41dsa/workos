from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from adapters.runtime.deepseek import DeepSeekRuntimeAdapter
from adapters.runtime.dify import (
    DifyRuntimeAdapter,
    extract_reply_from_outputs,
    resolve_dify_request_url,
)
from adapters.runtime.host_url import rewrite_localhost_for_container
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
        "deepseek",
        "coze",
        "n8n",
        "langgraph",
    }


def test_resolve_dify_request_url_keeps_full_path() -> None:
    assert (
        resolve_dify_request_url("http://localhost/v1/workflows/run")
        == "http://localhost/v1/workflows/run"
    )
    assert resolve_dify_request_url("http://localhost/") == "http://localhost"
    assert resolve_dify_request_url("http://localhost") == "http://localhost"


def test_extract_reply_from_plain_text_output() -> None:
    assert (
        extract_reply_from_outputs(
            {"text": "您好，非常抱歉给您带来不好的体验。请您提供订单号。"}
        )
        == "您好，非常抱歉给您带来不好的体验。请您提供订单号。"
    )
    assert extract_reply_from_outputs({"reply": "优先 reply", "text": "次要"}) == "优先 reply"
    assert (
        extract_reply_from_outputs({"text": '{"reply": "json 内 reply"}'}) == "json 内 reply"
    )


def test_rewrite_localhost_for_container(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WORKOS_REWRITE_LOCALHOST", "1")
    monkeypatch.setenv("WORKOS_DOCKER_HOST_GATEWAY", "172.17.0.1")
    assert (
        rewrite_localhost_for_container("http://localhost/v1/workflows/run")
        == "http://172.17.0.1/v1/workflows/run"
    )
    assert (
        rewrite_localhost_for_container("http://example.com/v1/workflows/run")
        == "http://example.com/v1/workflows/run"
    )


@pytest.mark.asyncio
async def test_dify_workflow_execute_payload() -> None:
    adapter = DifyRuntimeAdapter()
    config = RuntimeConfig(
        runtime_id=str(uuid4()),
        provider="dify",
        endpoint="http://localhost/v1/workflows/run",
        auth_config={"api_key": "app-test-key"},
    )

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content = b'{"workflow_run_id":"run_1","task_id":"task_1","data":{"status":"succeeded","outputs":{"answer":"ok"}}}'
    mock_response.json.return_value = {
        "workflow_run_id": "run_1",
        "task_id": "task_1",
        "data": {"status": "succeeded", "outputs": {"answer": "ok"}},
    }

    mock_client = AsyncMock()
    mock_client.__aenter__.return_value = mock_client
    mock_client.__aexit__.return_value = None
    mock_client.post = AsyncMock(return_value=mock_response)

    with patch("adapters.runtime.dify.httpx.AsyncClient", return_value=mock_client):
        result = await adapter.execute(
            config,
            {"query": "处理 ACME 询盘", "task_input": {"customer": "ACME"}},
            {"agent_code": "sales-agent", "user_id": "allen"},
        )

    assert result.status == "success"
    assert result.output["outputs"]["answer"] == "ok"
    assert result.provider_ref["workflow_run_id"] == "run_1"
    assert result.provider_ref.get("dify_task_id") == "task_1"
    assert "task_id" not in result.output
    call_kwargs = mock_client.post.await_args
    assert call_kwargs.args[0] == "http://localhost/v1/workflows/run"
    body = call_kwargs.kwargs["json"]
    assert body["response_mode"] == "blocking"
    assert body["user"] == "allen"
    assert body["inputs"]["query"] == "处理 ACME 询盘"
    assert body["inputs"]["customer"] == "ACME"
    assert call_kwargs.kwargs["headers"]["Authorization"] == "Bearer app-test-key"


@pytest.mark.asyncio
async def test_deepseek_execute_responses_api() -> None:
    adapter = DeepSeekRuntimeAdapter()
    config = RuntimeConfig(
        runtime_id=str(uuid4()),
        provider="deepseek",
        endpoint="https://api.deepseek.com",
        auth_config={"api_key": "sk-test-deepseek"},
        extra={
            "model": "deepseek-flash",
            "temperature": 0.2,
            "max_output_tokens": 512,
            "reasoning_effort": "none",
        },
    )
    reply_text = "您好，订单已发出。"
    payload = {
        "id": "resp_1",
        "object": "response",
        "status": "completed",
        "output_text": reply_text,
        "output": [
            {
                "type": "message",
                "role": "assistant",
                "content": [{"type": "output_text", "text": reply_text}],
            }
        ],
        "usage": {"input_tokens": 10, "output_tokens": 8, "total_tokens": 18},
    }
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content = b'{"id":"resp_1"}'
    mock_response.json.return_value = payload
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value = mock_client
    mock_client.__aexit__.return_value = None
    mock_client.post = AsyncMock(return_value=mock_response)

    with patch("adapters.runtime.deepseek.httpx.AsyncClient", return_value=mock_client):
        result = await adapter.execute(
            config,
            {
                "inputs": {"draft_prompt": "根据物流状态起草回复"},
                "query": "物流延误投诉",
            },
            {"agent_code": "customer-service-agent"},
        )

    assert result.status == "success"
    assert result.provider == "deepseek"
    assert result.output["reply"] == reply_text
    assert result.output["model"] == "deepseek-flash"
    assert result.output["api"] == "responses"
    assert result.provider_ref["id"] == "resp_1"
    call_kwargs = mock_client.post.await_args
    assert call_kwargs.args[0] == "https://api.deepseek.com/responses"
    body = call_kwargs.kwargs["json"]
    assert body["model"] == "deepseek-flash"
    assert body["stream"] is False
    assert body["input"] == "根据物流状态起草回复"
    assert "客服助手" in body["instructions"]
    assert body["max_output_tokens"] == 512
    assert body["reasoning"] == {"effort": "none"}
    assert call_kwargs.kwargs["headers"]["Authorization"] == "Bearer sk-test-deepseek"


@pytest.mark.asyncio
async def test_deepseek_injects_agent_system_prompt_and_profile() -> None:
    adapter = DeepSeekRuntimeAdapter()
    config = RuntimeConfig(
        runtime_id=str(uuid4()),
        provider="deepseek",
        endpoint="https://api.deepseek.com",
        auth_config={"api_key": "sk-test"},
        extra={"model": "deepseek-flash"},
    )
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content = b'{"id":"resp_profile"}'
    mock_response.json.return_value = {
        "id": "resp_profile",
        "status": "completed",
        "output_text": "ok",
        "output": [],
        "usage": {},
    }
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value = mock_client
    mock_client.__aexit__.return_value = None
    mock_client.post = AsyncMock(return_value=mock_response)

    with patch("adapters.runtime.deepseek.httpx.AsyncClient", return_value=mock_client):
        result = await adapter.execute(
            config,
            {"inputs": {"draft_prompt": "起草回复"}},
            {
                "step_type": "runtime_draft",
                "system_prompt": "You are Customer Service Agent.",
                "agent_name": "客服 Agent",
                "agent_role": "客服数字员工",
                "agent_goal": "处理物流滞留等客诉",
            },
        )

    assert result.status == "success"
    instructions = mock_client.post.await_args.kwargs["json"]["instructions"]
    assert "You are Customer Service Agent." in instructions
    assert "名称：客服 Agent" in instructions
    assert "角色：客服数字员工" in instructions
    assert "目标：处理物流滞留等客诉" in instructions
    assert "企业客服助手" in instructions


@pytest.mark.asyncio
async def test_deepseek_default_model_is_flash() -> None:
    adapter = DeepSeekRuntimeAdapter()
    config = RuntimeConfig(
        runtime_id=str(uuid4()),
        provider="deepseek",
        endpoint="https://api.deepseek.com",
        auth_config={"api_key": "sk-test"},
        extra={},
    )
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content = b'{"id":"x"}'
    mock_response.json.return_value = {
        "id": "x",
        "status": "completed",
        "output_text": "ok",
        "output": [],
        "usage": {},
    }
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value = mock_client
    mock_client.__aexit__.return_value = None
    mock_client.post = AsyncMock(return_value=mock_response)

    with patch("adapters.runtime.deepseek.httpx.AsyncClient", return_value=mock_client):
        result = await adapter.execute(config, {"query": "hi"}, {})

    assert result.status == "success"
    body = mock_client.post.await_args.kwargs["json"]
    assert mock_client.post.await_args.args[0] == "https://api.deepseek.com/responses"
    assert body["model"] == "deepseek-flash"
    assert body["reasoning"] == {"effort": "none"}
    assert body["max_output_tokens"] == 2048
    assert result.output["model"] == "deepseek-flash"


@pytest.mark.asyncio
async def test_deepseek_missing_api_key() -> None:
    adapter = DeepSeekRuntimeAdapter()
    config = RuntimeConfig(
        runtime_id=str(uuid4()),
        provider="deepseek",
        endpoint="https://api.deepseek.com",
        auth_config={},
    )
    result = await adapter.execute(config, {"query": "hi"}, {})
    assert result.status == "error"
    assert result.error["code"] == "RUNTIME_NOT_CONFIGURED"


@pytest.mark.asyncio
async def test_dify_explicit_inputs_not_merged() -> None:
    adapter = DifyRuntimeAdapter()
    config = RuntimeConfig(
        runtime_id=str(uuid4()),
        provider="dify",
        endpoint="http://localhost/v1/workflows/run",
        auth_config={"api_key": "app-test-key"},
    )
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content = b'{"data":{"status":"succeeded","outputs":{}}}'
    mock_response.json.return_value = {"data": {"status": "succeeded", "outputs": {}}}
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value = mock_client
    mock_client.__aexit__.return_value = None
    mock_client.post = AsyncMock(return_value=mock_response)

    with patch("adapters.runtime.dify.httpx.AsyncClient", return_value=mock_client):
        await adapter.execute(
            config,
            {
                "inputs": {"ticket_id": "T-1", "priority": "high"},
                "query": "should-not-appear",
                "task_input": {"customer": "ignored"},
            },
            {"agent_code": "sales-agent", "user_id": "allen"},
        )

    assert mock_client.post.await_args.args[0] == "http://localhost/v1/workflows/run"
    body = mock_client.post.await_args.kwargs["json"]
    assert body["inputs"] == {"ticket_id": "T-1", "priority": "high"}
