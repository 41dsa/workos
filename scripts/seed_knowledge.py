"""Seed knowledge documents, chunks, and memories for Stage 7."""

from __future__ import annotations

import uuid

from infrastructure.db.models.knowledge import KnowledgeSpaceModel
from infrastructure.db.session import SessionLocal
from scripts import seed_agent_platform as agent_seed
from scripts import seed_identity as identity_seed
from services.knowledge_service.service import KnowledgeService

DOC_X100_POLICY_ID = uuid.UUID("99999999-9999-9999-9999-999999999901")
DOC_QUOTE_GUIDE_ID = uuid.UUID("99999999-9999-9999-9999-999999999902")
MEMORY_SALES_ID = uuid.UUID("99999999-9999-9999-9999-999999999911")

X100_AFTER_SALES = """
X100 售后政策
1. 整机质保 12 个月，核心部件质保 24 个月。
2. 开箱损坏 7 日内可换货，需保留原包装与凭证。
3. 远程支持工作日 9:00-18:00，紧急故障提供 4 小时响应。
4. 非人为损坏免费维修；人为损坏按配件成本收费。
5. 企业客户可签订扩展保修，覆盖上门服务。
""".strip()

QUOTE_GUIDE = """
询盘报价指引
1. 确认客户等级、信用与历史合同条款。
2. 核对产品型号、数量、交期与库存。
3. 标准价来自 ERP 价目表，折扣需权限；超过授权需审批。
4. 对外发送报价属于 R4 风险，必须人工批准。
5. ACME 为战略客户，可优先保障 X100 交期。
""".strip()


def seed() -> None:
    session = SessionLocal()
    try:
        space = session.get(KnowledgeSpaceModel, agent_seed.KNOWLEDGE_PRODUCT_ID)
        if space is None:
            session.add(
                KnowledgeSpaceModel(
                    id=agent_seed.KNOWLEDGE_PRODUCT_ID,
                    name="产品与售后知识",
                    description="产品手册、售后政策与 FAQ",
                    visibility="internal",
                )
            )
            session.commit()

        service = KnowledgeService(session)
        existing = {doc.name for doc in service.list_documents(agent_seed.KNOWLEDGE_PRODUCT_ID)}
        if "X100 售后政策" not in existing:
            service.add_document(
                agent_seed.KNOWLEDGE_PRODUCT_ID,
                name="X100 售后政策",
                content=X100_AFTER_SALES,
                source_type="manual",
                metadata={"demo": True, "product": "X100"},
            )
        if "询盘报价指引" not in existing:
            service.add_document(
                agent_seed.KNOWLEDGE_PRODUCT_ID,
                name="询盘报价指引",
                content=QUOTE_GUIDE,
                source_type="manual",
                metadata={"demo": True, "topic": "quote"},
            )

        memories = service.list_memories(user_id=identity_seed.USERS[0]["id"])
        if not any("ACME" in item.content for item in memories):
            service.create_memory(
                scope="user",
                content="Allen 偏好：处理 ACME 询盘时优先检查库存与战略折扣策略。",
                user_id=identity_seed.USERS[0]["id"],
                agent_id=agent_seed.AGENT_DEFS[0]["id"],
                importance=0.8,
                metadata={"demo": True},
            )

        print("Knowledge seed completed.")
        print(f"Space documents: {len(service.list_documents(agent_seed.KNOWLEDGE_PRODUCT_ID))}")
    finally:
        session.close()


if __name__ == "__main__":
    seed()
