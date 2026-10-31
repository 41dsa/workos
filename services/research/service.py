"""Research service: search via Adapter, then compose a report from real hits only."""

from __future__ import annotations

from typing import Any

from adapters.search.web_search import search_web


class ResearchService:
    def search(self, query: str, *, limit: int = 8) -> dict[str, Any]:
        return search_web(query, limit=limit)

    def compose_report(self, *, query: str, search_payload: dict[str, Any]) -> dict[str, Any]:
        hits = list(search_payload.get("hits") or [])
        provider = str(search_payload.get("provider") or "unknown")
        raw_answer = str(search_payload.get("raw_answer") or "").strip()

        bullet_lines: list[str] = []
        sources: list[dict[str, Any]] = []
        for index, hit in enumerate(hits[:8], start=1):
            title = str(hit.get("title") or f"来源 {index}")
            snippet = str(hit.get("snippet") or "").strip()
            url = hit.get("url")
            bullet_lines.append(f"{index}. {title}" + (f"：{snippet[:160]}" if snippet else ""))
            sources.append(
                {
                    "title": title,
                    "excerpt": snippet[:220],
                    "url": url,
                    "provider": hit.get("source") or provider,
                }
            )

        if not bullet_lines and raw_answer:
            bullet_lines.append(raw_answer[:400])
            sources.append(
                {
                    "title": query,
                    "excerpt": raw_answer[:220],
                    "url": None,
                    "provider": provider,
                }
            )

        if bullet_lines:
            summary = (
                f"针对「{query}」检索到 {len(sources)} 条公开来源（{provider}）。"
                f"要点：{bullet_lines[0][:180]}"
            )
            report_body = "\n".join(bullet_lines)
        else:
            summary = (
                f"针对「{query}」未检索到可用公开结果（provider={provider}）。"
                "请更换关键词或配置 Tavily API Key。"
            )
            report_body = summary

        recommendations: list[str] = []
        if sources:
            recommendations.append("基于公开来源交叉验证关键数据，再进入内部报价或立项。")
            if "竞品" in query or "对比" in query or "市场" in query:
                recommendations.append("建议补充官网定价页与评测文章，形成竞品对比表。")
        else:
            recommendations.append("扩大检索词（英文品类名 / 竞品品牌）后重试。")

        return {
            "query": query,
            "provider": provider,
            "summary": summary,
            "answer": f"{summary}\n\n{report_body}",
            "report": {
                "title": f"研究报告：{query}",
                "body": report_body,
                "hit_count": len(hits),
            },
            "recommendations": recommendations,
            "sources": sources,
        }
