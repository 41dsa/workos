"""Generate real channel copy via DeepSeek; fall back to None for template path."""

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


def generate_content_body(
    session: Session,
    *,
    brief: str,
    title: str,
    channel: str,
    product: str,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Returns {body, provider, fallback, error?}.
    body is None when LLM unavailable — caller should use template.
    """
    runtime_id = _resolve_deepseek_runtime_id(session)
    if runtime_id is None:
        return {
            "body": None,
            "provider": None,
            "fallback": True,
            "error": {"code": "DEEPSEEK_UNAVAILABLE", "message": "未找到可用的 DeepSeek Runtime"},
        }

    channel_label = {
        "wechat": "微信公众号",
        "xiaohongshu": "小红书",
        "email": "营销邮件",
        "site": "官网",
    }.get(channel, channel or "公众号")

    prompt = (
        f"请为「{channel_label}」撰写一篇完整可发布的种草/推广正文，不要只写提纲。\n"
        f"标题：{title}\n"
        f"产品：{product}\n"
        f"创作要求：{brief}\n\n"
        "要求：\n"
        "1. 输出完整中文正文（含小标题亦可），至少 400 字；\n"
        "2. 有开场痛点、产品卖点、使用场景、行动号召；\n"
        "3. 不要输出 JSON、markdown 代码围栏或「提纲」字样；\n"
        "4. 不要编造未提供的虚假认证或销量数据，可用合理占位表述。"
    )

    try:
        from services.runtime_gateway.gateway import RuntimeGateway

        ctx = dict(context or {})
        result = RuntimeGateway(session).execute_sync(
            runtime_id,
            input_data={
                "inputs": {
                    "draft_prompt": prompt,
                    "query": brief,
                    "user_message": brief,
                },
                "query": brief,
                "text": prompt,
            },
            context={
                "agent_code": ctx.get("agent_code") or "content-agent",
                "step_type": "runtime_draft",
                "user_id": str(ctx.get("user_id") or "workos"),
                "system_prompt": ctx.get("system_prompt") or "",
                "agent_name": ctx.get("agent_name") or "内容运营 Agent",
                "agent_role": ctx.get("agent_role") or "",
                "agent_goal": ctx.get("agent_goal") or "",
            },
        )
    except Exception as exc:  # noqa: BLE001
        return {
            "body": None,
            "provider": "deepseek",
            "fallback": True,
            "error": {"code": "DRAFT_LLM_FAILED", "message": str(exc)},
        }

    output = result.output if isinstance(result.output, dict) else {}
    reply = str(output.get("reply") or "").strip()
    if result.status != "success" or not reply:
        return {
            "body": None,
            "provider": result.provider or "deepseek",
            "fallback": True,
            "error": result.error
            or {"code": "EMPTY_REPLY", "message": "DeepSeek 未返回文案正文"},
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
