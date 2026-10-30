from adapters.runtime.base_http import BaseHttpRuntimeAdapter


class CozeRuntimeAdapter(BaseHttpRuntimeAdapter):
    provider = "coze"
    health_path = "/open_api/v2/chat"
    execute_path = "/open_api/v2/chat"
