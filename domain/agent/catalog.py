"""Product-visible Agent catalog after scenario contraction."""

from __future__ import annotations

# Shown in AI 员工 / Studio pickers (expand as Phase 2/3 agents land).
VISIBLE_AGENT_CODES: frozenset[str] = frozenset(
    {
        "customer-service-agent",
        "knowledge-agent",
        "data-agent",
        "research-agent",
        "content-agent",
        "meeting-agent",
    }
)

# Kept in DB and callable for legacy tests; hidden from product UI lists.
HIDDEN_KEEP_AGENT_CODES: frozenset[str] = frozenset(
    {
        "sales-agent",
        "scm-agent",
    }
)

# Empty shells — not listed in product UI.
SHELL_AGENT_CODES: frozenset[str] = frozenset(
    {
        "hr-agent",
        "gtm-agent",
        "ipd-agent",
        "operations-agent",
        "finance-agent",
    }
)

# Demo codes still runnable via API for regression; not listed on /demos by default.
HIDDEN_DEMO_CODES: frozenset[str] = frozenset(
    {
        "inquiry",
        "supplier-risk",
    }
)


def is_agent_visible(code: str) -> bool:
    """Product list: six scenario agents + user-created customs; hide legacy/shells."""
    if code in HIDDEN_KEEP_AGENT_CODES or code in SHELL_AGENT_CODES:
        return False
    if code in VISIBLE_AGENT_CODES:
        return True
    # Custom codes created via API /「新建 AI 员工」默认可见。
    return True


def is_system_protected_agent(code: str) -> bool:
    """Seeded product / legacy agents cannot be deleted from UI."""
    return (
        code in VISIBLE_AGENT_CODES
        or code in HIDDEN_KEEP_AGENT_CODES
        or code in SHELL_AGENT_CODES
    )


def is_demo_listed(code: str) -> bool:
    return code not in HIDDEN_DEMO_CODES
