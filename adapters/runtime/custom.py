from adapters.runtime.base_http import BaseHttpRuntimeAdapter


class CustomRuntimeAdapter(BaseHttpRuntimeAdapter):
    """HTTP custom runtime; MockRuntime is selected when endpoint starts with mock://."""

    provider = "custom"
    health_path = "/health"
    execute_path = "/execute"
