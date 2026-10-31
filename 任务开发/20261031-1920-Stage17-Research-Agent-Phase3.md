# Stage 17 — 竞品研究 Agent Phase3

## 完成内容

- Adapter：`adapters/search/web_search.py`（DuckDuckGo Instant Answer 默认；可选 Tavily）
- Tool：`web_search` → ResearchService → Adapter（禁止硬编码假结果）
- Agent：`research-agent` 可见；计划 `web_search` + 整理报告 skill（R1/R2）
- 输出：统一协议，`result.report` + `sources` 写入 Task.output（不建 research_reports 表）
- Demo：`competitor-research`；Copilot 关键词；本地工具试跑 sample

## 验收

- unit：`test_web_search` / planner / catalog
- integration：`test_research_agent_phase3`

## Commit 文案

```
feat(research-agent): Phase3 web_search Adapter and competitor research demo

Add DuckDuckGo/Tavily search Tool, research-agent plan with R1/R2 auto report
and sources in Task.output, plus demos and tests.
```
