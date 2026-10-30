from pydantic import BaseModel, Field


class DemoRunRequest(BaseModel):
    auto_approve: bool = Field(default=False, description="询盘 Demo 是否自动批准发送客户")
