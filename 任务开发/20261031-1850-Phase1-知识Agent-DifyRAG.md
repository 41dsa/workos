# Phase 1：企业知识 Agent（Dify RAG）+ 场景收缩

## 拍板落地

- 知识主路径：Dify RAG（无 endpoint / 失败时回退 WorkOS hybrid，并标记 `fallback`）
- Sales/SCM：列表隐藏，API `include_hidden` 可取回；Demo run 仍可测
- 空壳 Agent：不展示
- 数据分析数据源默认：客服关系表（Phase 2）

## 交付

- `domain/agent/catalog.py` / `result_protocol.py`
- knowledge 计划：`runtime_rag` + skill 整理
- TaskEngine：`_execute_runtime_rag`、统一 Task.output
- Seed：knowledge-agent → Dify Runtime
- 测试：14 项相关用例通过

## 使用

1. 运行时页为 Dify 配置真实知识库工作流地址与 Key  
2. AI 员工仅见「企业知识 Agent」「客服 Agent」  
3. 创建 knowledge-agent 任务或跑「知识问答」Demo  
4. Task Detail / Timeline 可见 `runtime.dify_rag` 或 `runtime.knowledge_fallback` 与 sources  

## 下一步

Phase 2 数据分析 Agent（统计 Tool → Business API → PG）。
