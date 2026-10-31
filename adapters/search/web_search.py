"""Real web search via DuckDuckGo Instant Answer and optional Tavily."""

from __future__ import annotations

from typing import Any, Protocol

import httpx

from infrastructure.config.settings import get_settings


class WebSearchAdapter(Protocol):
    def search(self, query: str, *, limit: int = 8) -> dict[str, Any]:
        ...


def search_web(query: str, *, limit: int = 8) -> dict[str, Any]:
    settings = get_settings()
    provider = (settings.web_search_provider or "duckduckgo").strip().lower()
    if provider == "tavily" and settings.tavily_api_key:
        return TavilySearchAdapter(api_key=settings.tavily_api_key).search(query, limit=limit)
    return DuckDuckGoSearchAdapter().search(query, limit=limit)


class DuckDuckGoSearchAdapter:
    """Uses DuckDuckGo Instant Answer JSON API (no API key)."""

    ENDPOINT = "https://api.duckduckgo.com/"

    def search(self, query: str, *, limit: int = 8) -> dict[str, Any]:
        cleaned = (query or "").strip()
        if not cleaned:
            raise ValueError("search query is required")
        params = {
            "q": cleaned,
            "format": "json",
            "no_html": "1",
            "skip_disambig": "1",
        }
        with httpx.Client(timeout=20.0, follow_redirects=True) as client:
            response = client.get(self.ENDPOINT, params=params)
            response.raise_for_status()
            payload = response.json()

        hits: list[dict[str, Any]] = []
        abstract = str(payload.get("AbstractText") or "").strip()
        abstract_url = str(payload.get("AbstractURL") or "").strip()
        heading = str(payload.get("Heading") or "").strip()
        if abstract:
            hits.append(
                {
                    "title": heading or cleaned,
                    "snippet": abstract[:500],
                    "url": abstract_url or None,
                    "source": str(payload.get("AbstractSource") or "DuckDuckGo"),
                }
            )

        for topic in payload.get("RelatedTopics") or []:
            if len(hits) >= limit:
                break
            if isinstance(topic, dict) and topic.get("Topics"):
                for nested in topic.get("Topics") or []:
                    if len(hits) >= limit:
                        break
                    hit = _ddg_topic_hit(nested)
                    if hit:
                        hits.append(hit)
                continue
            hit = _ddg_topic_hit(topic)
            if hit:
                hits.append(hit)

        for item in payload.get("Results") or []:
            if len(hits) >= limit:
                break
            if not isinstance(item, dict):
                continue
            text = str(item.get("Text") or "").strip()
            url = str(item.get("FirstURL") or "").strip()
            if not text and not url:
                continue
            hits.append(
                {
                    "title": text[:120] or url,
                    "snippet": text[:500],
                    "url": url or None,
                    "source": "DuckDuckGo",
                }
            )

        return {
            "provider": "duckduckgo",
            "query": cleaned,
            "hit_count": len(hits),
            "hits": hits[:limit],
            "raw_answer": abstract or None,
        }


class TavilySearchAdapter:
    ENDPOINT = "https://api.tavily.com/search"

    def __init__(self, *, api_key: str) -> None:
        self._api_key = api_key

    def search(self, query: str, *, limit: int = 8) -> dict[str, Any]:
        cleaned = (query or "").strip()
        if not cleaned:
            raise ValueError("search query is required")
        body = {
            "api_key": self._api_key,
            "query": cleaned,
            "max_results": max(1, min(limit, 10)),
            "include_answer": True,
        }
        with httpx.Client(timeout=30.0) as client:
            response = client.post(self.ENDPOINT, json=body)
            response.raise_for_status()
            payload = response.json()

        hits: list[dict[str, Any]] = []
        for item in payload.get("results") or []:
            if not isinstance(item, dict):
                continue
            hits.append(
                {
                    "title": str(item.get("title") or "")[:200],
                    "snippet": str(item.get("content") or item.get("snippet") or "")[:500],
                    "url": item.get("url"),
                    "source": "Tavily",
                }
            )
            if len(hits) >= limit:
                break
        return {
            "provider": "tavily",
            "query": cleaned,
            "hit_count": len(hits),
            "hits": hits,
            "raw_answer": payload.get("answer"),
        }


def _ddg_topic_hit(topic: Any) -> dict[str, Any] | None:
    if not isinstance(topic, dict):
        return None
    text = str(topic.get("Text") or "").strip()
    url = str(topic.get("FirstURL") or "").strip()
    if not text and not url:
        return None
    return {
        "title": text.split(" - ")[0][:120] if text else url,
        "snippet": text[:500],
        "url": url or None,
        "source": "DuckDuckGo",
    }
