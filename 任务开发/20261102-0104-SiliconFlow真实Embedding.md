# SiliconFlow 真实 Embedding

## 完成内容

- `embed_text` / `embed_texts`：有 `SILICONFLOW_API_KEY` 时调用 `POST {base}/embeddings`
- 默认模型 `Qwen/Qwen3-VL-Embedding-8B`；无 Key 或请求失败回退 `mock_embed`
- Settings / `.env` / compose 透传；知识入库与检索走统一 embed 入口

## 稍后配置

```bash
SILICONFLOW_API_KEY=sk-你的密钥
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1
SILICONFLOW_EMBEDDING_MODEL=Qwen/Qwen3-VL-Embedding-8B
```

填 Key 后重启 API，并在「企业知识」对已有文档点「重建索引」。

## 验收

- `pytest tests/unit/test_knowledge_embeddings.py` 通过
- 无 Key：行为与原先 mock 一致
- 有 Key：新入库/重建后 hybrid 语义分使用 SiliconFlow 向量
