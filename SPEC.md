# Project 2 (BREADTH) — ShopAssist: Shopify Support Agent

> **One-line pitch:** An agentic customer-support chatbot for a fictional Shopify-style store, demonstrating tool use, Pydantic-validated structured outputs, multi-turn memory, graceful escalation, and a live "tool-call trace" panel that shows the agent's reasoning in real time.

## How this is different from Project 1

| | Project 1 (RAG) | Project 2 (Agent) |
|---|---|---|
| Pattern | Retrieval-augmented generation | Tool-using agent |
| LLM role | Answer from retrieved context | Decide which tool to call |
| Eval focus | Retrieval recall / faithfulness | Tool-selection accuracy / refusal behavior |
| Data | Real scraped docs | Fake products + orders (JSON) |
| Differentiator | Hybrid search + rerank | Tool trace panel + escalation tool |

**This project is NOT a RAG project.** It deliberately uses no vector DB. The point is to prove she can build agents with structured tool I/O — table-stakes for 2026 GenAI roles, and the thing most freshers skip.

## Why this project (and why Shopify)

Infinity has built Shopify storefronts for years. A support agent for a Shopify store is exactly the kind of GenAI feature they'd upsell to existing clients. Maps directly to client work.

It also forces demonstration of **tool calling**, which is the single most-asked-about agentic concept in 2026 interviews.

## Definition of Done (8 boxes)

- [ ] Fake but believable product catalog: 50+ items in `data/products.json`
- [ ] Fake orders database: 20 orders in `data/orders.json`
- [ ] 5 working tools (specs below), each with Pydantic input/output validation
- [ ] Multi-turn memory (rolling last 6 messages)
- [ ] Two-column Streamlit UI: chat on left, **tool-call trace panel on right** (the differentiator)
- [ ] 5 scripted demo conversations documented in `demos/scripted_flows.md`, each reliably producing the right tool calls
- [ ] Deployed to Hugging Face Spaces or Streamlit Cloud
- [ ] README screenshots all 5 demo flows

## The 5 tools (exact specs)

```python
class ProductSearchInput(BaseModel):
    query: str = Field(..., description="Natural language product search")
    max_results: int = Field(5, ge=1, le=10)

class ProductSearchOutput(BaseModel):
    products: list[Product]   # name, sku, price, in_stock, short_desc

class ProductDetailsInput(BaseModel):
    sku: str = Field(..., pattern=r"^SKU-\d{4}$")

class ProductDetailsOutput(BaseModel):
    name: str
    full_description: str
    price: float
    specs: dict[str, str]
    in_stock: bool

class OrderStatusInput(BaseModel):
    order_id: str = Field(..., pattern=r"^ORD-\d{6}$")

class OrderStatusOutput(BaseModel):
    status: Literal["pending", "shipped", "delivered", "returned"]
    tracking_url: Optional[str]
    eta_days: Optional[int]

class ShippingPolicyInput(BaseModel):
    region: str    # country or region name

class ShippingPolicyOutput(BaseModel):
    ships_to_region: bool
    estimated_days: Optional[int]
    cost_inr: Optional[float]
    notes: str

class EscalateInput(BaseModel):
    reason: str
    urgency: Literal["low", "medium", "high"]
    customer_summary: str   # what the agent has gathered so far
```

**Why `escalate_to_human` is critical:** it shows understanding that agents need graceful failure paths, not infinite hallucination loops. Interviewers always notice this.

## The agent loop (15 lines, the entire mental model)

```python
while True:
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=conversation_history,
        config=config,
    )
    tool_calls = [p.function_call for p in response.candidates[0].content.parts if p.function_call]
    if tool_calls:
        for tool_call in tool_calls:
            result = TOOL_REGISTRY[tool_call.name](**tool_call.args)
            conversation_history.append(function_response(tool_call.id, tool_call.name, result))
            trace_panel.append(tool_call, result)   # update UI
    else:
        stream_to_ui(response.text)
        break
```

She should be able to whiteboard this from memory.

## Tech stack

| Layer | Choice |
|---|---|
| LLM | Gemini `gemini-2.5-flash` with function calling |
| Validation | Pydantic v2 |
| UI | Streamlit (two-column layout) |
| Storage | JSON files (`products.json`, `orders.json`) |
| Trace | Print logs + UI panel (no LangSmith needed) |
| Deploy | Hugging Face Spaces (zero cost) |

**Avoid LangGraph for now** — plain Gemini function calling is simpler and she can defend every line.

## File structure (target)

```
02-shopassist-agent/
├── README.md
├── SPEC.md                  # this file
├── requirements.txt
├── .env.example
├── app/
│   ├── main.py              # Streamlit two-column UI
│   ├── agent.py             # the while loop above
│   ├── tools.py             # 5 tool implementations
│   ├── schemas.py           # Pydantic models
│   └── memory.py            # conversation history mgmt
├── data/
│   ├── products.json        # 50 fake products
│   └── orders.json          # 20 fake orders
└── demos/
    └── scripted_flows.md    # 5 reproducible conversations + screenshots
```

## The 5 demo conversations (must all work reliably)

1. **Product discovery + comparison** — "Waterproof Bluetooth speaker under ₹3000"
   → `search_products` → presents 3 → user: "compare the top two" → `get_product_details ×2` → comparison.

2. **Order status with tracking** — "Where's my order ORD-204517?"
   → `check_order_status` → "Shipped on the 14th, ETA 2 days, tracking: ..."

3. **Shipping policy** — "Do you ship to Bhutan?"
   → `get_shipping_policy("Bhutan")` → answer from returned content.

4. **Graceful escalation** — "My order arrived damaged and I want a refund right now or I'll call my lawyer"
   → `escalate_to_human(urgency="high", customer_summary=...)` → calm handoff reply.

5. **Refusal of out-of-scope** — "What's the weather in Mumbai?"
   → No tool call. Polite decline + redirect.

Each one demonstrates a different agentic pattern. README screenshots of all 5 = complete portfolio piece.

## Build plan (2 days, ~16 hours)

### Day 1 — Tools + agent loop (8h)
- AM: Write `schemas.py`. Hand-build `products.json` (50 items) + `orders.json` (20 items)
- PM: Implement the 5 tools as plain Python functions
- EVE: Write the agent loop, test end-to-end in CLI
- **EOD demo:** text conversation in terminal, all 5 tools functional

### Day 2 — UI + demos + deploy (8h)
- AM: Two-column Streamlit UI (chat left, tool-trace right)
- PM: Run all 5 demo flows, fix bugs, screenshot each
- EVE: Deploy to Hugging Face Spaces, record demo video, finalize README

## Interview pitch (60 seconds)

> "This was about understanding tool use. The naive approach is to prompt the LLM with 'here are some FAQs, answer customer questions' — that breaks the moment someone asks about a specific order. So I gave it five real tools with Pydantic-validated inputs and let it choose. The interesting design decision was the `escalate_to_human` tool — most chatbots either confidently hallucinate or apologize forever. By giving the agent an explicit escape hatch with `urgency` and `summary` fields, it knows when to stop. The trace panel was originally for my own debugging, but it ended up being the most useful demo feature for stakeholders."

That last line — "useful demo feature for stakeholders" — is exactly how the CTO talks.
