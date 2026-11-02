# DeepSeek Runtime 切换到 Responses API

## 完成内容
- `adapters/runtime/deepseek.py`：`POST /responses`，请求体对齐官方 curl（`model` / `instructions` / `input` / `max_output_tokens` / `reasoning.effort` / `stream`）
- Seed DeepSeek Runtime config：`api_path=/responses`、`reasoning_effort=none`、`max_output_tokens=2048`
- 单测改为校验 Responses 路径与字段；运行时页提示更新

## 验收
- `pytest tests/unit/test_runtime_gateway.py` 通过
- 有效 `DEEPSEEK_API_KEY` 后，客服起草 / 知识整理走 `/responses`
