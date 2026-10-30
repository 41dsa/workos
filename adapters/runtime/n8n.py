from adapters.runtime.base_http import BaseHttpRuntimeAdapter


class N8nRuntimeAdapter(BaseHttpRuntimeAdapter):
    provider = "n8n"
    health_path = "/healthz"
    execute_path = "/webhook/workos-runtime"
