from typing import Any

from pydantic import BaseModel, Field


class DevToolExecuteRequest(BaseModel):
    tool_code: str = Field(min_length=1)
    input: dict[str, Any] = Field(default_factory=dict)
