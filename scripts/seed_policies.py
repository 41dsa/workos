"""Seed risk/approval policies."""

from __future__ import annotations

import uuid

from infrastructure.db.models.policy import PolicyModel
from infrastructure.db.session import SessionLocal

POLICIES = [
    {
        "id": uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbb1"),
        "name": "对外发送审批策略",
        "type": "approval",
        "rules": {
            "require_approval_levels": ["R4", "R5"],
            "require_approval_actions": ["CRM.sendMessage"],
        },
    },
    {
        "id": uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbb2"),
        "name": "财务高风险强制审批",
        "type": "risk",
        "rules": {
            "require_approval_levels": ["R5"],
            "description": "财务/合同/付款必须人工审批",
        },
    },
    {
        "id": uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbb3"),
        "name": "低风险自动执行",
        "type": "risk",
        "rules": {
            "auto_levels": ["R0", "R1", "R2"],
        },
    },
]


def seed() -> None:
    session = SessionLocal()
    try:
        for item in POLICIES:
            if session.get(PolicyModel, item["id"]) is None:
                session.add(
                    PolicyModel(
                        id=item["id"],
                        name=item["name"],
                        type=item["type"],
                        rules=item["rules"],
                        enabled=True,
                    )
                )
        session.commit()
        print("Policy seed completed.")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()
