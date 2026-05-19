"""Pydantic schemas for tool inputs/outputs.

These double as JSON Schema sources for the Gemini function-calling spec.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


# -------- Product --------

class Product(BaseModel):
    sku: str
    name: str
    category: str
    price_inr: float
    in_stock: bool
    short_desc: str


class ProductDetails(BaseModel):
    sku: str
    name: str
    category: str
    price_inr: float
    in_stock: bool
    full_description: str
    specs: dict[str, str]


# -------- Tool I/O --------

class ProductSearchInput(BaseModel):
    """Search the product catalog by free-text query."""
    query: str = Field(..., description="Natural-language product search, e.g. 'waterproof bluetooth speaker under 3000'")
    max_results: int = Field(5, ge=1, le=10, description="How many products to return")


class ProductSearchOutput(BaseModel):
    products: list[Product]
    total_matches: int


class ProductDetailsInput(BaseModel):
    """Fetch full details for one product by SKU."""
    sku: str = Field(..., pattern=r"^SKU-\d{4}$", description="Product SKU like SKU-0017")


class ProductDetailsOutput(BaseModel):
    product: Optional[ProductDetails] = None
    found: bool


class OrderStatusInput(BaseModel):
    """Look up the status of a customer order."""
    order_id: str = Field(..., pattern=r"^ORD-\d{6}$", description="Order ID like ORD-204517")


class OrderStatusOutput(BaseModel):
    found: bool
    order_id: str
    status: Optional[Literal["pending", "shipped", "delivered", "returned"]] = None
    tracking_url: Optional[str] = None
    eta_days: Optional[int] = None
    product_sku: Optional[str] = None
    order_date: Optional[str] = None


class ShippingPolicyInput(BaseModel):
    """Look up shipping rules for a destination region."""
    region: str = Field(..., description="Country or region name, e.g. 'India', 'Bhutan', 'United States'")


class ShippingPolicyOutput(BaseModel):
    region: str
    ships_to_region: bool
    estimated_days: Optional[int] = None
    cost_inr: Optional[float] = None
    notes: str


class EscalateInput(BaseModel):
    """Hand off the conversation to a human agent."""
    reason: str = Field(..., description="Short reason for escalating, e.g. 'damaged product, requesting refund'")
    urgency: Literal["low", "medium", "high"] = Field(..., description="How urgent is the issue")
    customer_summary: str = Field(..., description="Everything the agent has gathered so far about the customer's issue")


class EscalateOutput(BaseModel):
    ticket_id: str
    queued: bool
    estimated_wait_minutes: int
