"""Synthesize a research report from web_search hits via DeepSeek."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from infrastructure.config.settings import get_settings
from infrastructure.db.models.runtime import RuntimeModel


def _resolve_deepseek_runtime_id(session: Session) -> UUID | None:
    settings = get_settings()
    has_env_key = bool(settings.deepseek_api_key.strip())
    rows = list(
        session.scalars(
            select(RuntimeModel).where(
                RuntimeModel.provider == "deepseek",
                RuntimeModel.status == "active",
            )
        ).all()
    )
    for model in rows:
        auth = model.auth_config or {}
        if auth.get("api_key") or auth.get("token") or has_env_key:
            return model.id
    return None


def synthesize_research_report(
    session: Session,
    *,
    query: str,
    hits: list[dict[str, Any]],
    raw_answer: str | None = None,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    runtime_id = _resolve_deepseek_runtime_id(session)
    if runtime_id is None:
        return {
            "body": None,
            "provider": None,
            "fallback": True,
            "error": {"code": "DEEPSEEK_UNAVAILABLE", "message": "未找到可用的 DeepSeek Runtime"},
        }

    evidence: list[str] = []
    for index, hit in enumerate(hits[:8], start=1):
        evidence.append(
            f"[{index}] 标题={hit.get('title') or '未命名'}\n"
            f"链接={hit.get('url') or '无'}\n"
            f"摘录={str(hit.get('snippet') or '')[:420]}"
        )
    tavily_note = f"\n检索引擎摘要：{raw_answer[:500]}\n" if raw_answer else "\n"

    prompt = (
        f"用户研究问题：{query}\n"
        f"{tavily_note}"
        "公开检索摘录：\n"
        + ("\n\n".join(evidence) if evidence else "（无命中）")
        + "\n\n请基于以上摘录撰写一份中文「竞品/市场研究」报告正文，要求：\n"
        "1. 结构固定：一、主流品牌与定位；二、核心卖点对比；三、价格带；四、差评与痛点；五、结论与建议；\n"
        "2. 只使用摘录中可支撑的信息；没有具体品牌/价格时明确写「公开信息不足」，禁止编造具体数字；\n"
        "3. 不要复述「如何做竞品分析」的方法论教程，不要重复同一段落；\n"
        "4. 输出纯正文，不要 markdown 代码围栏，不要 JSON。"
    )

    try:
        from services.runtime_gateway.gateway import RuntimeGateway

        ctx = dict(context or {})
        result = RuntimeGateway(session).execute_sync(
            runtime_id,
            input_data={
                "inputs": {
                    "draft_prompt": prompt,
                    "query": query,
                    "user_message": query,
                },
                "query": query,
                "text": prompt,
            },
            context={
                "agent_code": ctx.get("agent_code") or "research-agent",
                "step_type": "runtime_draft",
                "user_id": str(ctx.get("user_id") or "workos"),
                "system_prompt": ctx.get("system_prompt")
                or "你是企业竞品研究分析师，只依据检索证据写报告，拒绝空泛方法论。",
                "agent_name": ctx.get("agent_name") or "研究 Agent",
                "agent_role": ctx.get("agent_role") or "",
                "agent_goal": ctx.get("agent_goal") or "",
            },
        )
    except Exception as exc:  # noqa: BLE001
        return {
            "body": None,
            "provider": "deepseek",
            "fallback": True,
            "error": {"code": "RESEARCH_LLM_FAILED", "message": str(exc)},
        }

    output = result.output if isinstance(result.output, dict) else {}
    reply = str(output.get("reply") or "").strip()
    if result.status != "success" or not reply:
        return {
            "body": None,
            "provider": result.provider or "deepseek",
            "fallback": True,
            "error": result.error
            or {"code": "EMPTY_REPLY", "message": "DeepSeek 未返回研究报告"},
            "usage": output.get("usage"),
            "tokens": output.get("tokens"),
            "cost_usd": output.get("cost_usd"),
        }

    return {
        "body": reply,
        "provider": result.provider or "deepseek",
        "fallback": False,
        "usage": output.get("usage"),
        "tokens": output.get("tokens"),
        "cost_usd": output.get("cost_usd"),
        "pricing": output.get("pricing"),
    }
