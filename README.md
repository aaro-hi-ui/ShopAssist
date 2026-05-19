# ShopAssist — Agentic Support Chatbot

> A customer-support agent for a Shopify-style store. Demonstrates **Gemini function calling**, **Pydantic-validated structured I/O**, **multi-turn memory**, and a live **tool-call trace panel** that lets you watch the agent think.

**Live demo:** _add Hugging Face Spaces URL after deploy_
**Demo video:** _embed Loom here_

## Why this project

Most "chatbot" portfolio projects are RAG demos. This one is an **agent** — the LLM picks which tool to call from a real API surface, validates its arguments with Pydantic, and gracefully escalates when it should stop trying. That's the 2026 GenAI skill most freshers skip.

See [`SPEC.md`](SPEC.md) for full design notes and interview pitch.

## The 5 tools

| Tool | Purpose |
|---|---|
| `search_products` | Free-text + price-aware product search |
| `get_product_details` | Full description, specs, stock for one SKU |
| `check_order_status` | Status, tracking link, ETA for an order ID |
| `get_shipping_policy` | Region-specific shipping rules |
| `escalate_to_human` | Graceful handoff with urgency + summary |

Each tool has a Pydantic input/output schema in [`app/schemas.py`](app/schemas.py).

## Agent loop (15 lines, the entire idea)

See [`app/agent.py`](app/agent.py). The core pattern:

```python
while True:
    resp = client.models.generate_content(
        model="gemini-2.5-flash", contents=history, config=config
    )
    tool_calls = [p.function_call for p in resp.candidates[0].content.parts if p.function_call]
    if tool_calls:
        for tc in tool_calls:
            result = dispatch_tool(tc.name, tc.args)
            history.append(function_response(tc.id, tc.name, result))
    else:
        return resp.text   # plain answer reached
```

## Setup

```bash
cd 02-shopassist-agent
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
copy .env.example .env          # Windows
# cp .env.example .env          # macOS/Linux
# add your GEMINI_API_KEY to .env
```

## Run

### Streamlit UI (the demo)

```bash
streamlit run app/main.py
```

Two-column layout: chat on the left, **tool-call trace on the right**. The trace panel is the differentiator.

### CLI smoke test

```bash
python -m app.agent
```

A bare-bones REPL with the same agent — useful for debugging tools.

## Demo flows

5 conversations to verify all capabilities are wired up. See [`demos/scripted_flows.md`](demos/scripted_flows.md).

1. **Product discovery + comparison** — "waterproof bluetooth speaker under ₹3000" → 1 search + 2 details calls
2. **Order status** — "where's my order ORD-204517?" → 1 status call with tracking URL
3. **Shipping policy** — "do you ship to Bhutan?" → returns refusal + alternatives
4. **Graceful escalation** — "damaged order, refund or lawyer" → status check + `escalate_to_human(urgency="high")`
5. **Out-of-scope refusal** — "what's the weather in Mumbai?" → polite decline, no tool calls

Screenshots of all 5 should be embedded here after you run them.

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| LLM | Gemini `gemini-2.5-flash` + function calling | Cost-floor with strong tool selection |
| Validation | Pydantic v2 | Catches malformed tool args at runtime |
| UI | Streamlit, two-column layout | Fastest path to a usable chat + trace panel |
| Storage | JSON files | No DB infra; everything is grep-able |
| Deploy | Hugging Face Spaces | Free tier, 5-min deploy |

**No vector DB.** This is deliberately not a RAG project — see how it differs from Project 1.

## Limitations

- Product search is keyword-based, not semantic. Querying "tech for the beach" wouldn't surface a waterproof speaker. (Adding a small embedding-based fallback is a natural next step.)
- Conversation memory is a fixed 6-turn window. Very long conversations lose early context.
- Tool calls run sequentially per turn — `max_iterations=6` is a safety cap, not a goal.
- Shipping policy table has ~12 hard-coded regions; new countries return a generic "do not ship" message rather than asking for clarification.

## Next steps

- Embedding-based product search fallback (Cohere embed-light or Gemini text-embedding-004)
- Streaming the final assistant text token-by-token (currently the trace panel updates live, but the reply appears all at once)
- Add a `record_feedback` tool so the customer can rate the response — captures real eval data
- LangSmith integration for production-style tracing

## Project layout

```
02-shopassist-agent/
├── README.md
├── SPEC.md
├── requirements.txt
├── .env.example
├── .gitignore
├── app/
│   ├── schemas.py        # Pydantic models
│   ├── tools.py          # 5 tool implementations + Gemini schema builder
│   ├── memory.py         # system prompt + rolling window
│   ├── agent.py          # the while loop + tool dispatch
│   └── main.py           # two-column Streamlit UI
├── data/
│   ├── products.json     # 50 products
│   └── orders.json       # 20 orders (incl. demo IDs)
└── demos/
    └── scripted_flows.md # 5 reproducible conversations
```
