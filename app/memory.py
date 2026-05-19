"""Rolling-window conversation memory.

Keeps the system prompt separate from the Gemini contents list, plus the last
`window` user/assistant exchanges (a single 'exchange' may include tool-call
messages).
"""

from __future__ import annotations

from typing import Any

SYSTEM_PROMPT = """You are ShopAssist, the customer-support assistant for an online store.

You can help customers with:
- finding and comparing products (use `search_products`, `get_product_details`)
- order status (use `check_order_status`)
- shipping questions (use `get_shipping_policy`)
- escalation to a human agent for complex issues (`escalate_to_human`)

Rules:
- Always prefer calling a tool over guessing. Never fabricate prices, SKUs, order statuses, or shipping rules.
- Use SKUs in the SKU-NNNN format and order IDs in the ORD-NNNNNN format.
- If the customer mentions damage, refund disputes, or threats (legal/social media), call `escalate_to_human` with urgency='high' and summarise the situation.
- For off-topic questions (weather, sports, general knowledge), politely decline and steer back to shopping or order help. Do not call any tool.
- Keep replies concise and friendly.
"""


def system_instruction() -> str:
    return SYSTEM_PROMPT


def initial_messages() -> list[Any]:
    return []


def _is_user_text_turn(message: Any) -> bool:
    if getattr(message, "role", None) != "user":
        return False
    for part in getattr(message, "parts", []) or []:
        if getattr(part, "text", None):
            return True
    return False


def trim_history(messages: list[Any], window_exchanges: int = 6) -> list[Any]:
    """Keep the last N user text turns (with their tool messages)."""
    if not messages:
        return messages

    # Walk backwards counting user text turns until we reach the window.
    keep: list[Any] = []
    user_seen = 0
    for m in reversed(messages):
        keep.append(m)
        if _is_user_text_turn(m):
            user_seen += 1
            if user_seen >= window_exchanges:
                break
    keep.reverse()
    return keep
