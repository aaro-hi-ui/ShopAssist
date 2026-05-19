"""The 5 tools the agent can call. Pure-Python over JSON files."""

from __future__ import annotations

import json
import random
import re
import string
from pathlib import Path

from app.schemas import (
    EscalateInput,
    EscalateOutput,
    OrderStatusInput,
    OrderStatusOutput,
    Product,
    ProductDetails,
    ProductDetailsInput,
    ProductDetailsOutput,
    ProductSearchInput,
    ProductSearchOutput,
    ShippingPolicyInput,
    ShippingPolicyOutput,
)

ROOT = Path(__file__).resolve().parent.parent
PRODUCTS_PATH = ROOT / "data" / "products.json"
ORDERS_PATH = ROOT / "data" / "orders.json"

_products_cache: list[dict] | None = None
_orders_cache: dict[str, dict] | None = None


def _load_products() -> list[dict]:
    global _products_cache
    if _products_cache is None:
        _products_cache = json.loads(PRODUCTS_PATH.read_text(encoding="utf-8"))
    return _products_cache


def _load_orders() -> dict[str, dict]:
    global _orders_cache
    if _orders_cache is None:
        rows = json.loads(ORDERS_PATH.read_text(encoding="utf-8"))
        _orders_cache = {row["order_id"]: row for row in rows}
    return _orders_cache


# ---------------- search_products ----------------

PRICE_PATTERN = re.compile(r"under\s*(?:rs\.?|₹|inr)?\s*(\d{2,6})", re.IGNORECASE)
ABOVE_PATTERN = re.compile(r"(?:above|over|more than)\s*(?:rs\.?|₹|inr)?\s*(\d{2,6})", re.IGNORECASE)
STOPWORDS = {"a", "an", "the", "for", "of", "in", "to", "with", "and", "or", "i", "want",
             "need", "looking", "find", "show", "me", "please", "any", "good", "best",
             "is", "are", "be", "do", "have", "under", "over", "above", "rs", "inr"}


def _extract_keywords(query: str) -> list[str]:
    cleaned = re.sub(r"[^\w\s]", " ", query.lower())
    return [w for w in cleaned.split() if w not in STOPWORDS and not w.isdigit() and len(w) > 2]


def search_products(payload: ProductSearchInput) -> ProductSearchOutput:
    products = _load_products()
    keywords = _extract_keywords(payload.query)

    max_price: float | None = None
    if m := PRICE_PATTERN.search(payload.query):
        max_price = float(m.group(1))
    min_price: float | None = None
    if m := ABOVE_PATTERN.search(payload.query):
        min_price = float(m.group(1))

    scored: list[tuple[int, dict]] = []
    for p in products:
        haystack = f"{p['name']} {p['short_desc']} {p['category']}".lower()
        score = sum(1 for kw in keywords if kw in haystack)
        if score == 0:
            continue
        if max_price is not None and p["price_inr"] > max_price:
            continue
        if min_price is not None and p["price_inr"] < min_price:
            continue
        scored.append((score, p))

    scored.sort(key=lambda x: (-x[0], x[1]["price_inr"]))
    top = [p for _, p in scored[: payload.max_results]]

    return ProductSearchOutput(
        products=[Product(
            sku=p["sku"], name=p["name"], category=p["category"],
            price_inr=p["price_inr"], in_stock=p["in_stock"], short_desc=p["short_desc"],
        ) for p in top],
        total_matches=len(scored),
    )


# ---------------- get_product_details ----------------

def get_product_details(payload: ProductDetailsInput) -> ProductDetailsOutput:
    for p in _load_products():
        if p["sku"] == payload.sku:
            return ProductDetailsOutput(
                found=True,
                product=ProductDetails(
                    sku=p["sku"], name=p["name"], category=p["category"],
                    price_inr=p["price_inr"], in_stock=p["in_stock"],
                    full_description=p["full_description"], specs=p["specs"],
                ),
            )
    return ProductDetailsOutput(found=False, product=None)


# ---------------- check_order_status ----------------

def check_order_status(payload: OrderStatusInput) -> OrderStatusOutput:
    orders = _load_orders()
    row = orders.get(payload.order_id)
    if row is None:
        return OrderStatusOutput(found=False, order_id=payload.order_id)
    return OrderStatusOutput(
        found=True,
        order_id=row["order_id"],
        status=row["status"],
        tracking_url=row.get("tracking_url"),
        eta_days=row.get("eta_days"),
        product_sku=row.get("product_sku"),
        order_date=row.get("order_date"),
    )


# ---------------- get_shipping_policy ----------------

SHIPPING_RULES: dict[str, dict] = {
    "india":        {"ships": True,  "days": 4,  "cost": 0.0,    "notes": "Free standard shipping anywhere in India. Same-day in metro cities."},
    "sri lanka":    {"ships": True,  "days": 10, "cost": 999.0,  "notes": "Customs duties at destination are the customer's responsibility."},
    "nepal":        {"ships": True,  "days": 10, "cost": 999.0,  "notes": "Customs duties at destination are the customer's responsibility."},
    "bangladesh":   {"ships": True,  "days": 12, "cost": 999.0,  "notes": "Customs duties at destination are the customer's responsibility."},
    "bhutan":       {"ships": False, "days": None, "cost": None, "notes": "We do not currently ship to Bhutan. Reach out to support for special arrangements."},
    "united states":{"ships": True,  "days": 14, "cost": 2499.0, "notes": "Customs duties at destination are the customer's responsibility."},
    "usa":          {"ships": True,  "days": 14, "cost": 2499.0, "notes": "Customs duties at destination are the customer's responsibility."},
    "united kingdom":{"ships": True, "days": 14, "cost": 2499.0, "notes": "Customs duties at destination are the customer's responsibility."},
    "uk":           {"ships": True,  "days": 14, "cost": 2499.0, "notes": "Customs duties at destination are the customer's responsibility."},
    "australia":    {"ships": True,  "days": 18, "cost": 2999.0, "notes": "Customs duties at destination are the customer's responsibility."},
    "canada":       {"ships": True,  "days": 16, "cost": 2799.0, "notes": "Customs duties at destination are the customer's responsibility."},
    "uae":          {"ships": True,  "days": 8,  "cost": 1499.0, "notes": "Standard customs apply."},
    "united arab emirates": {"ships": True, "days": 8, "cost": 1499.0, "notes": "Standard customs apply."},
}


def get_shipping_policy(payload: ShippingPolicyInput) -> ShippingPolicyOutput:
    key = payload.region.strip().lower()
    rule = SHIPPING_RULES.get(key)
    if rule is None:
        return ShippingPolicyOutput(
            region=payload.region,
            ships_to_region=False,
            estimated_days=None,
            cost_inr=None,
            notes=f"We do not currently ship to {payload.region}. Contact support to inquire about special arrangements.",
        )
    return ShippingPolicyOutput(
        region=payload.region,
        ships_to_region=rule["ships"],
        estimated_days=rule["days"],
        cost_inr=rule["cost"],
        notes=rule["notes"],
    )


# ---------------- escalate_to_human ----------------

def _random_ticket() -> str:
    return "TKT-" + "".join(random.choices(string.digits, k=6))


def escalate_to_human(payload: EscalateInput) -> EscalateOutput:
    wait = {"low": 30, "medium": 10, "high": 2}.get(payload.urgency, 15)
    return EscalateOutput(
        ticket_id=_random_ticket(),
        queued=True,
        estimated_wait_minutes=wait,
    )


# ---------------- registry ----------------

TOOL_REGISTRY = {
    "search_products":     (ProductSearchInput,  search_products),
    "get_product_details": (ProductDetailsInput, get_product_details),
    "check_order_status":  (OrderStatusInput,    check_order_status),
    "get_shipping_policy": (ShippingPolicyInput, get_shipping_policy),
    "escalate_to_human":   (EscalateInput,       escalate_to_human),
}


def _pydantic_to_tool_schema(model_cls) -> dict:
    """Strip Pydantic-specific keys so Gemini accepts the JSON Schema."""
    schema = model_cls.model_json_schema()
    # remove unsupported keys recursively
    def clean(node):
        if isinstance(node, dict):
            return {k: clean(v) for k, v in node.items() if k not in {"title"}}
        if isinstance(node, list):
            return [clean(x) for x in node]
        return node
    return clean(schema)


def build_gemini_tool_declarations() -> list[dict]:
    specs = []
    for name, (input_model, _fn) in TOOL_REGISTRY.items():
        description = (input_model.__doc__ or "").strip()
        specs.append({
            "name": name,
            "description": description,
            "parameters": _pydantic_to_tool_schema(input_model),
        })
    return specs


def dispatch_tool(name: str, raw_args: dict) -> dict:
    """Validate args with Pydantic and call the underlying function."""
    if name not in TOOL_REGISTRY:
        return {"error": f"Unknown tool: {name}"}
    input_model, fn = TOOL_REGISTRY[name]
    parsed = input_model.model_validate(raw_args)
    result = fn(parsed)
    return result.model_dump()
