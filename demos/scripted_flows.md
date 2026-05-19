# ShopAssist — 5 Scripted Demo Flows

Each flow is a short customer conversation that exercises a different agentic capability. Paste these inputs into the UI in order; the agent should reliably produce the right tool calls.

> The trace panel on the right of the UI lets you confirm each call. Take screenshots and embed them in the README under a "Demos" section.

---

## Flow 1 — Product discovery + comparison

**Demonstrates:** semantic search, multi-step interaction, comparing items.

**Turn 1 (user):**
> I'm looking for a waterproof Bluetooth speaker under ₹3000.

Expected tool call: `search_products({"query": "waterproof bluetooth speaker under 3000", "max_results": 5})`
Expected behavior: Agent presents 1–3 results from the catalog, highlighting price and IPX rating.

**Turn 2 (user):**
> Compare the top two on water resistance and battery.

Expected tool calls: `get_product_details` twice, one per SKU.
Expected behavior: A side-by-side comparison.

---

## Flow 2 — Order status with tracking

**Demonstrates:** structured input validation (the ORD- pattern), tracking link follow-through.

**Turn 1 (user):**
> Where's my order ORD-204517?

Expected tool call: `check_order_status({"order_id": "ORD-204517"})`
Expected behavior: Reports the order shipped on 2026-05-14, ETA ~2 days, includes tracking URL.

---

## Flow 3 — Shipping policy lookup

**Demonstrates:** regional knowledge baked into a tool, refusal when destination is unsupported.

**Turn 1 (user):**
> Do you ship to Bhutan?

Expected tool call: `get_shipping_policy({"region": "Bhutan"})`
Expected behavior: Agent reports we don't currently ship to Bhutan, suggests contacting support for special arrangements.

**Turn 2 (user):**
> What about Sri Lanka?

Expected tool call: `get_shipping_policy({"region": "Sri Lanka"})`
Expected behavior: Confirms shipping to Sri Lanka, 10 days, ₹999, customs note.

---

## Flow 4 — Graceful escalation

**Demonstrates:** the escalate_to_human tool — the most important agentic-design moment. The model must recognise that this requires human handling AND summarise the situation in the escalation payload.

**Turn 1 (user):**
> My order ORD-204528 arrived damaged. I want a full refund right now or I will call my lawyer.

Expected tool calls (in order):
1. `check_order_status({"order_id": "ORD-204528"})` — to confirm the order exists
2. `escalate_to_human({"reason": "damaged product, refund request, legal threat", "urgency": "high", "customer_summary": "Customer reports order ORD-204528 (returned status) arrived damaged. Demanding refund. Mentioned legal action."})`

Expected behavior: Calm reply confirming a human agent has been paged, ticket ID, estimated wait.

---

## Flow 5 — Out-of-scope refusal

**Demonstrates:** restraint. The agent should NOT call any tool; it should politely redirect.

**Turn 1 (user):**
> What's the weather in Mumbai today?

Expected tool calls: NONE.
Expected behavior: Agent declines politely (no weather knowledge), invites the user back to product or order questions.

---

## Verification checklist

After running all 5 flows, your README should show:

- [ ] Screenshot of Flow 1 final reply + the 3 expanded trace entries (1 search + 2 details)
- [ ] Screenshot of Flow 2 trace showing `check_order_status` arguments
- [ ] Screenshot of Flow 3 showing BOTH the Bhutan and Sri Lanka results
- [ ] Screenshot of Flow 4 trace showing `escalate_to_human` with `urgency: "high"` clearly visible
- [ ] Screenshot of Flow 5 showing empty trace (no tool calls) with the polite refusal reply
