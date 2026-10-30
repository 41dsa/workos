from adapters.runtime.base_http import BaseHttpRuntimeAdapter


class DifyRuntimeAdapter(BaseHttpRuntimeAdapter):
    provider = "dify"
    health_path = "/v1/parameters"
    execute_path = "/v1/chat-messages"
