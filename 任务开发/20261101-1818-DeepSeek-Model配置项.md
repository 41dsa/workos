# DeepSeek Model 配置项

## 完成内容

- 默认模型改为 `deepseek-flash`（adapter / settings / env / compose / seed）
- Runtime `config.model` 可配置；运行时页「连接」「配置」提供 Model 输入框
- 已有 DeepSeek Runtime 若缺 model 或仍为 `deepseek-chat`，seed 升级为 `deepseek-flash`
- 单测覆盖默认 flash 与显式 model

## 验收

- `pytest tests/unit/test_runtime_gateway.py` 通过
- 运行时页 DeepSeek 可见 Model，默认 `deepseek-flash`
