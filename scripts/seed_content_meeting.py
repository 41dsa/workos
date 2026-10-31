"""Seed content-agent / meeting-agent tools and bindings."""

from __future__ import annotations

import uuid

from sqlalchemy import select

from infrastructure.db.models.agent import AgentModel, AgentToolModel
from infrastructure.db.models.tool import ToolModel, ToolVersionModel
from infrastructure.db.session import SessionLocal

CONTENT_AGENT_ID = uuid.UUID("88888888-8888-8888-8888-888888888812")
MEETING_AGENT_ID = uuid.UUID("88888888-8888-8888-8888-888888888813")

CONTENT_TOOLS = [
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc4001"),
        "Draft Content",
        "draft_content",
        "R2",
        {"brief": {"type": "string"}, "channel": {"type": "string"}, "product": {"type": "string"}},
        "content",
    ),
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc4002"),
        "Publish Content",
        "publish_content",
        "R4",
        {"draft_no": {"type": "string"}},
        "content",
    ),
]

MEETING_TOOLS = [
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc5001"),
        "Summarize Meeting",
        "summarize_meeting",
        "R2",
        {"transcript": {"type": "string"}, "title": {"type": "string"}},
        "meeting",
    ),
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc5002"),
        "Extract Action Items",
        "extract_action_items",
        "R1",
        {"meeting_no": {"type": "string"}, "transcript": {"type": "string"}},
        "meeting",
    ),
]


def _ensure_tool(session, *, tool_id, name, code, risk_level, properties, layer) -> None:
    existing = session.get(ToolModel, tool_id)
    input_schema = {"type": "object", "properties": properties}
    endpoint = f"workos://{layer}/{code}"
    if existing is not None:
        existing.name = name
        existing.code = code
        existing.endpoint = endpoint
        existing.risk_level = risk_level
        existing.input_schema = input_schema
        existing.enabled = True
        return
    session.add(
        ToolModel(
            id=tool_id,
            name=name,
            code=code,
            type="api",
            description=f"{layer} tool {code}",
            input_schema=input_schema,
            output_schema={"type": "object"},
            endpoint=endpoint,
            risk_level=risk_level,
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
            tool_id=tool_id,
            version=1,
            input_schema=input_schema,
            output_schema={"type": "object"},
            endpoint=endpoint,
            config={"layer": layer},
            status="published",
        )
    )


def _ensure_agent_tool(session, *, agent_id: uuid.UUID, tool_id: uuid.UUID) -> None:
    existing = session.scalar(
        select(AgentToolModel).where(
            AgentToolModel.agent_id == agent_id,
            AgentToolModel.tool_id == tool_id,
        )
    )
    if existing is not None:
        return
    session.add(AgentToolModel(id=uuid.uuid4(), agent_id=agent_id, tool_id=tool_id))


def seed() -> None:
    session = SessionLocal()
    try:
        for row in [*CONTENT_TOOLS, *MEETING_TOOLS]:
            _ensure_tool(
                session,
                tool_id=row[0],
                name=row[1],
                code=row[2],
                risk_level=row[3],
                properties=row[4],
                layer=row[5],
            )

        content_agent = session.get(AgentModel, CONTENT_AGENT_ID) or session.scalar(
            select(AgentModel).where(AgentModel.code == "content-agent")
        )
        if content_agent is not None:
            for tool_id, *_rest in CONTENT_TOOLS:
                _ensure_agent_tool(session, agent_id=content_agent.id, tool_id=tool_id)

        meeting_agent = session.get(AgentModel, MEETING_AGENT_ID) or session.scalar(
            select(AgentModel).where(AgentModel.code == "meeting-agent")
        )
        if meeting_agent is not None:
            for tool_id, *_rest in MEETING_TOOLS:
                _ensure_agent_tool(session, agent_id=meeting_agent.id, tool_id=tool_id)

        session.commit()
        print("Content/meeting seed completed: draft/publish + summarize/actions tools")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()
