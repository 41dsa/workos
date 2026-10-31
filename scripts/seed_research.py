"""Seed research-agent web_search Tool and agent bindings."""

from __future__ import annotations

import uuid

from sqlalchemy import select

from infrastructure.db.models.agent import AgentModel, AgentToolModel
from infrastructure.db.models.tool import ToolModel, ToolVersionModel
from infrastructure.db.session import SessionLocal

RESEARCH_AGENT_ID = uuid.UUID("88888888-8888-8888-8888-888888888811")
WEB_SEARCH_TOOL_ID = uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc3001")


def _ensure_tool(session) -> None:
    existing = session.get(ToolModel, WEB_SEARCH_TOOL_ID)
    input_schema = {
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "limit": {"type": "integer"},
        },
        "required": ["query"],
    }
    endpoint = "workos://research/web_search"
    if existing is not None:
        existing.name = "Web Search"
        existing.code = "web_search"
        existing.endpoint = endpoint
        existing.risk_level = "R1"
        existing.input_schema = input_schema
        existing.enabled = True
        existing.description = "Public web search via Adapter (DuckDuckGo / Tavily)"
        return
    session.add(
        ToolModel(
            id=WEB_SEARCH_TOOL_ID,
            name="Web Search",
            code="web_search",
            type="api",
            description="Public web search via Adapter (DuckDuckGo / Tavily)",
            input_schema=input_schema,
            output_schema={"type": "object"},
            endpoint=endpoint,
            risk_level="R1",
            timeout_ms=30000,
            retry_policy={"max_attempts": 2, "backoff": "exponential"},
            enabled=True,
            version=1,
        )
    )
    session.flush()
    session.add(
        ToolVersionModel(
            id=uuid.uuid4(),
            tool_id=WEB_SEARCH_TOOL_ID,
            version=1,
            input_schema=input_schema,
            output_schema={"type": "object"},
            endpoint=endpoint,
            config={"layer": "research"},
            status="published",
        )
    )


def seed() -> None:
    session = SessionLocal()
    try:
        _ensure_tool(session)
        agent = session.get(AgentModel, RESEARCH_AGENT_ID) or session.scalar(
            select(AgentModel).where(AgentModel.code == "research-agent")
        )
        if agent is not None:
            existing = session.scalar(
                select(AgentToolModel).where(
                    AgentToolModel.agent_id == agent.id,
                    AgentToolModel.tool_id == WEB_SEARCH_TOOL_ID,
                )
            )
            if existing is None:
                session.add(
                    AgentToolModel(
                        id=uuid.uuid4(),
                        agent_id=agent.id,
                        tool_id=WEB_SEARCH_TOOL_ID,
                    )
                )
        session.commit()
        print("Research seed completed: web_search + research-agent binding")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()
