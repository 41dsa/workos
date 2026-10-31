"""Web search adapters (real HTTP APIs — never hardcoded fake results)."""

from adapters.search.web_search import WebSearchAdapter, search_web

__all__ = ["WebSearchAdapter", "search_web"]
