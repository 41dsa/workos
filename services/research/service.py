"""Research service: search via Adapter, then compose a report from real hits only."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from adapters.search.web_search import search_web


_LOW_SIGNAL_TITLE_TOKENS = (
    "不是你想象中的那样",
    "人人都是产品经理",
    "你才是",
    "方法论",
    "如何做竞品分析",
    "竞品分析模板",
)


class ResearchService:
    def __init__(self, session: Session | None = None) -> None:
        self._session = session

    def search(self, query: str, *, limit: int = 8) -> dict[str, Any]:
        return search_web(query, limit=limit)

    def compose_report(
        self,
        *,
        query: str,
        search_payload: dict[str, Any],
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        hits = self._filter_hits(list(search_payload.get("hits") or []))
        provider = str(search_payload.get("provider") or "unknown")
        raw_answer = str(search_payload.get("raw_answer") or "").strip()

        sources: list[dict[str, Any]] = []
        bullet_lines: list[str] = []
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

        llm_meta: dict[str, Any] = {"llm_fallback": True}
        report_body = ""
        if self._session is not None and (hits or raw_answer):
            from services.research.llm_report import synthesize_research_report

            synthesized = synthesize_research_report(
                self._session,
                query=query,
                hits=hits,
                raw_answer=raw_answer or None,
                context=context,
            )
            llm_meta = {
                "llm_provider": synthesized.get("provider"),
                "llm_fallback": bool(synthesized.get("fallback")),
                "llm_error": synthesized.get("error"),
                "tokens": synthesized.get("tokens"),
                "cost_usd": synthesized.get("cost_usd"),
                "usage": synthesized.get("usage"),
                "pricing": synthesized.get("pricing"),
            }
            if synthesized.get("body"):
                report_body = str(synthesized["body"]).strip()

        if not report_body:
            if bullet_lines:
                report_body = (
                    f"针对「{query}」的公开检索摘录（{provider}，LLM 未生成完整报告时的回退）：\n\n"
                    + "\n".join(bullet_lines)
                )
            else:
                report_body = (
                    f"针对「{query}」未检索到可用公开结果（provider={provider}）。"
                    "请更换关键词或检查 Tavily API Key。"
                )

        summary = report_body[:220].replace("\n", " ")
        if len(report_body) > 220:
            summary = f"{summary}…"

        recommendations: list[str] = []
        if sources:
            recommendations.append("对报告中的价格与差评点，建议再打开原文链接交叉验证。")
            if any(token in query for token in ("竞品", "对比", "市场", "价格")):
                recommendations.append("可补充品牌官网定价页与电商评价页，完善价格带与差评样本。")
        else:
            recommendations.append("扩大检索词（英文品类名 / 具体品牌）后重试。")

        return {
            "query": query,
            "provider": provider,
            "summary": summary,
            "answer": report_body,
            "report": {
                "title": f"研究报告：{query}",
                "body": report_body,
                "hit_count": len(hits),
            },
            "recommendations": recommendations,
            "sources": sources,
            **llm_meta,
        }

    @staticmethod
    def _filter_hits(hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Drop duplicate / low-signal tutorial pages that pollute competitive briefs."""
        seen_urls: set[str] = set()
        seen_titles: set[str] = set()
        filtered: list[dict[str, Any]] = []
        for hit in hits:
            title = str(hit.get("title") or "").strip()
            url = str(hit.get("url") or "").strip()
            title_key = title.lower()
            if any(token in title for token in _LOW_SIGNAL_TITLE_TOKENS):
                continue
            if url and url in seen_urls:
                continue
            if title_key and title_key in seen_titles:
                continue
            if url:
                seen_urls.add(url)
            if title_key:
                seen_titles.add(title_key)
            filtered.append(hit)
        return filtered
