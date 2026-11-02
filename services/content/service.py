from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import NotFoundError, ValidationFailedError
from infrastructure.db.repositories.content_meeting_repository import ContentMeetingRepository


class ContentService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = ContentMeetingRepository(session)

    def draft_content(
        self,
        *,
        brief: str,
        title: str | None = None,
        channel: str = "wechat",
        product: str | None = None,
        body: str | None = None,
        meta: dict | None = None,
    ) -> dict:
        cleaned = (brief or "").strip()
        if not cleaned:
            raise ValidationFailedError("brief 必填")
        channel_name = (channel or "wechat").strip() or "wechat"
        product_name = (product or "").strip() or "产品"
        draft_title = (title or "").strip() or f"{product_name}内容稿"
        rendered = (body or "").strip() or self._render_draft(
            brief=cleaned, channel=channel_name, product=product_name, title=draft_title
        )
        draft_no = self._next_no("CD")
        model = self._repo.create_draft(
            draft_no=draft_no,
            title=draft_title,
            channel=channel_name,
            brief=cleaned,
            body=rendered,
            data={"product": product_name, **(meta or {})},
        )
        self._session.commit()
        payload = self._draft_payload(model)
        if meta:
            payload.update({key: value for key, value in meta.items() if key not in payload})
        return payload

    def publish_content(self, draft_no: str) -> dict:
        cleaned = (draft_no or "").strip()
        if not cleaned:
            raise ValidationFailedError("draft_no 必填")
        try:
            model = self._repo.publish_draft(cleaned)
        except KeyError as exc:
            raise NotFoundError(f"内容草稿不存在: {cleaned}") from exc
        self._session.commit()
        return self._draft_payload(model)

    def list_drafts(self, *, limit: int = 20) -> list[dict]:
        return [self._draft_payload(item) for item in self._repo.list_drafts(limit=limit)]

    @staticmethod
    def _render_draft(*, brief: str, channel: str, product: str, title: str) -> str:
        channel_label = {
            "wechat": "公众号",
            "xiaohongshu": "小红书",
            "email": "邮件",
            "site": "官网",
        }.get(channel, channel)
        return (
            f"【{channel_label}】{title}\n\n"
            f"核心卖点围绕「{product}」展开。\n"
            f"创作 brief：{brief}\n\n"
            f"正文提纲：\n"
            f"1. 开场痛点：对应客户真实场景\n"
            f"2. 方案亮点：{product} 如何解决\n"
            f"3. 社会证明：案例 / 数据占位\n"
            f"4. 行动号召：引导咨询或下单\n\n"
            f"— 由 Content Agent 生成，待人工审阅后发布"
        )

    @staticmethod
    def _next_no(prefix: str) -> str:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        return f"{prefix}{stamp}{str(uuid4().int)[-4:]}"

    @staticmethod
    def _draft_payload(model) -> dict:
        return {
            "draft_no": model.draft_no,
            "title": model.title,
            "channel": model.channel,
            "brief": model.brief,
            "body": model.body,
            "status": model.status,
            "data": model.data or {},
            "created_at": model.created_at.isoformat() if model.created_at else None,
        }
