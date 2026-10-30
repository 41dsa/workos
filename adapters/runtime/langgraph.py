from adapters.runtime.base_http import BaseHttpRuntimeAdapter


class LangGraphRuntimeAdapter(BaseHttpRuntimeAdapter):
    provider = "langgraph"
    health_path = "/ok"
    execute_path = "/runs/wait"
