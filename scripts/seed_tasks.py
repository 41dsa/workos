"""Seed demo tasks covering required statuses."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from infrastructure.db.models.task import TaskExecutionModel, TaskModel
from infrastructure.db.session import SessionLocal
from scripts import seed_agent_platform as agent_seed
from scripts import seed_identity as identity_seed
from services.task_engine.engine import TaskEngine

ALLEN_ID = identity_seed.USERS[0]["id"]
SALES_AGENT_ID = agent_seed.AGENT_DEFS[0]["id"]
SCM_AGENT_ID = agent_seed.AGENT_DEFS[2]["id"]
KNOWLEDGE_AGENT_ID = agent_seed.AGENT_DEFS[6]["id"]


def seed() -> None:
    session = SessionLocal()
    try:
        engine = TaskEngine(session)

        # Live demo path: inquire -> WAITING_APPROVAL at send step
        from sqlalchemy import select

        inquiry_marker = "seed:acme-x100-inquiry"
        existing_tasks = session.scalars(select(TaskModel)).all()
        has_inquiry = any((task.input or {}).get("marker") == inquiry_marker for task in existing_tasks)
        if not has_inquiry:
            inquiry = engine.create_task(
                title="处理 ACME 500台 X100 询盘",
                user_id=ALLEN_ID,
                agent_id=SALES_AGENT_ID,
                description="Demo 1：客户询盘自动处理",
                risk_level="R4",
                input_data={
                    "marker": inquiry_marker,
                    "query": "帮我处理 ACME 的500台 X100 询盘",
                    "customer": "ACME Corporation",
                    "product": "X100",
                    "quantity": 500,
                },
                auto_start=True,
            )
            print(f"Inquiry task created: {inquiry.id} status={inquiry.status}")

        # Static historical tasks for list/dashboard coverage
        samples = [
            ("RUNNING", SALES_AGENT_ID, "跟进 Global Retail 报价"),
            ("WAITING_APPROVAL", SALES_AGENT_ID, "发送星海集团报价邮件"),
            ("COMPLETED", KNOWLEDGE_AGENT_ID, "X100 售后政策问答"),
            ("FAILED", SCM_AGENT_ID, "Supplier B 交期预测失败"),
            ("PAUSED", SALES_AGENT_ID, "华东科技商机补充材料"),
            ("COMPLETED", SCM_AGENT_ID, "Supplier A 风险初判"),
            ("COMPLETED", SALES_AGENT_ID, "SO-10291 交期确认"),
            ("RUNNING", SCM_AGENT_ID, "库存水位异常核查"),
            ("WAITING_APPROVAL", SALES_AGENT_ID, "对外发送 Campaign 邮件"),
            ("COMPLETED", KNOWLEDGE_AGENT_ID, "ProMax 8 规格检索"),
            ("FAILED", SALES_AGENT_ID, "CRM 商机写入超时"),
            ("PAUSED", KNOWLEDGE_AGENT_ID, "知识库重索引等待"),
            ("COMPLETED", SALES_AGENT_ID, "SO-10292 客户跟进"),
            ("COMPLETED", SCM_AGENT_ID, "华东供应链延期复核"),
            ("RUNNING", SALES_AGENT_ID, "SO-10293 库存预留"),
            ("WAITING_APPROVAL", SALES_AGENT_ID, "合同草稿发送审批"),
            ("COMPLETED", KNOWLEDGE_AGENT_ID, "Enterprise Suite FAQ"),
            ("FAILED", SCM_AGENT_ID, "星辰制造物流异常"),
            ("COMPLETED", SALES_AGENT_ID, "SO-10294 回访完成"),
            ("PAUSED", SCM_AGENT_ID, "采购建议人工接管中"),
        ]

        for index, (status, agent_id, title) in enumerate(samples, start=1):
            task_id = uuid.UUID(f"aaaaaaaa-aaaa-aaaa-aaaa-{index:012d}")
            if session.get(TaskModel, task_id) is not None:
                continue
            now = datetime.now(UTC)
            session.add(
                TaskModel(
                    id=task_id,
                    title=title,
                    description=f"Seed task #{index}",
                    agent_id=agent_id,
                    user_id=ALLEN_ID,
                    status=status,
                    risk_level="R3" if status == "WAITING_APPROVAL" else "R2",
                    input={"seed": True, "index": index},
                    output={"seed": True} if status == "COMPLETED" else None,
                    current_step=status.lower(),
                    started_at=now if status != "CREATED" else None,
                    completed_at=now if status in {"COMPLETED", "FAILED", "CANCELLED"} else None,
                )
            )
            session.flush()
            session.add(
                TaskExecutionModel(
                    id=uuid.uuid4(),
                    task_id=task_id,
                    attempt=1,
                    status=status,
                    plan={"id": f"seed-plan-{index}", "steps": []},
                    context={"seed": True},
                    result={"seed": True} if status == "COMPLETED" else None,
                    error={"message": "seed failure"} if status == "FAILED" else None,
                    started_at=now,
                    completed_at=now if status in {"COMPLETED", "FAILED", "CANCELLED"} else None,
                )
            )

        session.commit()
        print("Task seed completed.")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()
