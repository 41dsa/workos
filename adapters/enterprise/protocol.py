from __future__ import annotations

from typing import Any, Protocol


class EnterpriseSystemAdapter(Protocol):
    provider: str
    system_type: str

    def health_check(self, config: dict[str, Any]) -> dict[str, Any]: ...

    def fetch_objects(self, config: dict[str, Any]) -> list[dict[str, Any]]: ...

    def execute(
        self,
        tool_code: str,
        input_data: dict[str, Any],
        *,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """Execute a system tool. Return None when the adapter does not own the tool."""
        ...
