"""Unified Agent run output protocol (all Agents)."""

from __future__ import annotations

from typing import Any


def build_agent_run_result(
    *,
    run_id: str,
    agent_id: str | None,
    task_id: str,
    status: str,
    summary: str,
    result: dict[str, Any] | None = None,
    actions: list[Any] | None = None,
    need_human: bool = False,
    sources: list[Any] | None = None,
    error: dict[str, Any] | str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "run_id": run_id,
        "agent_id": agent_id,
        "task_id": task_id,
        "status": status,
        "summary": summary,
        "result": result or {},
        "actions": actions or [],
        "need_human": need_human,
        "sources": sources or [],
        "error": error,
    }
    if extra:
        payload.update(extra)
    return payload


def extract_sources_from_runtime_output(output: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not output:
        return []
    sources: list[dict[str, Any]] = []
    for key in ("sources", "citations", "references"):
        value = output.get(key)
        if isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    sources.append(item)
                elif isinstance(item, str) and item.strip():
                    sources.append({"title": item.strip()})
    outputs = output.get("outputs")
    if isinstance(outputs, dict):
        sources.extend(extract_sources_from_runtime_output(outputs))
    return sources
