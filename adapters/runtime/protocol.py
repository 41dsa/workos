from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(slots=True)
class RuntimeConfig:
    runtime_id: str
    provider: str
    endpoint: str | None = None
    auth_config: dict[str, Any] = field(default_factory=dict)
    capabilities: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class RuntimeResult:
    """WorkOS-normalized runtime result. Never treat provider ids as WorkOS task ids."""

    status: str
    output: dict[str, Any] = field(default_factory=dict)
    error: dict[str, Any] | None = None
    provider: str | None = None
    duration_ms: int | None = None
    raw: dict[str, Any] | None = None
    # Filled by RuntimeGateway after persisting runtime_executions
    execution_id: str | None = None
    # External provider references only (e.g. Dify workflow_run_id)
    provider_ref: dict[str, Any] = field(default_factory=dict)


class RuntimeAdapter(Protocol):
    provider: str

    async def execute(
        self,
        runtime_config: RuntimeConfig,
        input_data: dict[str, Any],
        context: dict[str, Any],
    ) -> RuntimeResult: ...

    async def stream(
        self,
        runtime_config: RuntimeConfig,
        input_data: dict[str, Any],
        context: dict[str, Any],
    ) -> AsyncIterator[dict[str, Any]]: ...

    async def cancel(self, runtime_config: RuntimeConfig, execution_ref: str) -> bool: ...

    async def health_check(self, runtime_config: RuntimeConfig) -> dict[str, Any]: ...
