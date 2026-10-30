from __future__ import annotations

from typing import Any, Protocol


class EnterpriseSystemAdapter(Protocol):
    provider: str
    system_type: str

    def health_check(self, config: dict[str, Any]) -> dict[str, Any]: ...

    def fetch_objects(self, config: dict[str, Any]) -> list[dict[str, Any]]: ...
