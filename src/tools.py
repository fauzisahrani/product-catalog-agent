"""Agent tools for product search, detail lookup, and shortlist management."""

from __future__ import annotations

from typing import Annotated, Any, Dict, Optional

from langchain.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage
from langgraph.prebuilt import InjectedState
from langgraph.types import Command

from catalog import ProductNotFound
from src.services import (
    HybridSearchEngine,
    enforce_char_limit,
    format_product_for_llm,
)

# Shared engine instance used by tools (can be swapped in tests if needed)
_engine = HybridSearchEngine()


def set_search_engine(engine: HybridSearchEngine) -> None:
    """Override the module-level HybridSearchEngine (primarily for testing)."""
    global _engine
    _engine = engine


@tool
async def search_products(
    query: str,
    category: Optional[str] = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Any:
    """Search the product catalog by name, SKU/code, or description.

    Uses hybrid semantic + keyword search. Automatically selects a high-confidence
    single match, or returns up to 5 candidates with a clarification question when
    results are ambiguous.
    """
    result = await _engine.search_async(query, category=category)
    if result.get("status") == "selected":
        payload_str = enforce_char_limit(result)
        return Command(
            update={
                "selected_product": result["product"],
                "messages": [
                    ToolMessage(content=payload_str, tool_call_id=tool_call_id)
                ],
            }
        )
    return enforce_char_limit(result)


@tool
def get_product_details(
    product_id: str,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Any:
    """Fetch full details (price, stock, description, UOM) for a specific product_id."""
    pid = (product_id or "").strip()
    if not pid:
        return enforce_char_limit(
            {
                "status": "error",
                "message": "A non-empty product_id is required.",
            }
        )
    try:
        raw = _engine.get_product(pid)
    except ProductNotFound:
        return enforce_char_limit(
            {
                "status": "not_found",
                "product_id": pid,
                "message": (
                    f"Product '{pid}' was not found in the catalog. "
                    "Please search for the product first to get a valid product ID."
                ),
            }
        )

    formatted = format_product_for_llm(raw, desc_limit=550)
    payload_str = enforce_char_limit({"status": "ok", "product": formatted})
    return Command(
        update={
            "selected_product": formatted,
            "messages": [
                ToolMessage(content=payload_str, tool_call_id=tool_call_id)
            ],
        }
    )


@tool
def add_to_shortlist(
    product_id: str,
    quantity: int = 1,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Any:
    """Add a product and positive integer quantity to the user's shortlist."""
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        return enforce_char_limit(
            {
                "status": "invalid_quantity",
                "product_id": product_id,
                "quantity": quantity,
                "message": (
                    f"Invalid quantity '{quantity}'. Quantity must be a positive whole number (>= 1)."
                ),
            }
        )

    pid = (product_id or "").strip()
    try:
        product = _engine.get_product(pid)
    except ProductNotFound:
        return enforce_char_limit(
            {
                "status": "not_found",
                "product_id": pid,
                "message": (
                    f"Cannot add unknown product '{pid}' to shortlist. "
                    "Search the catalog first to confirm the exact product ID."
                ),
            }
        )

    item = {
        "id": product["id"],
        "code": product["code"],
        "name": product["name"],
        "unit_price": product.get("price"),
        "currency": product.get("currency", "MYR"),
        "uom": product.get("uom"),
        "quantity": quantity,
    }
    payload: Dict[str, Any] = {
        "status": "added",
        "item": item,
        "message": f"Added {quantity} x {product['name']} ({product['id']}) to shortlist.",
    }
    if product.get("price") is None:
        payload["note"] = "This product currently has no unit price listed (price is null)."

    payload_str = enforce_char_limit(payload)
    return Command(
        update={
            "shortlist": [item],
            "messages": [
                ToolMessage(content=payload_str, tool_call_id=tool_call_id)
            ],
        }
    )


@tool
def get_shortlist(
    state: Annotated[Dict[str, Any], InjectedState],
) -> str:
    """View the current shortlist from agent state with item subtotals and running total."""
    shortlist = state.get("shortlist") or []
    if not shortlist:
        return enforce_char_limit(
            {
                "status": "empty",
                "items": [],
                "running_total": 0.0,
                "currency": "MYR",
                "message": "Your shortlist is currently empty.",
            }
        )

    items_out = []
    running_total = 0.0
    unpriced_ids = []
    currency = "MYR"

    for entry in shortlist:
        qty = int(entry.get("quantity", 0))
        unit_price = entry.get("unit_price")
        currency = entry.get("currency") or currency
        if unit_price is None:
            subtotal = None
            unpriced_ids.append(entry["id"])
        else:
            subtotal = round(float(unit_price) * qty, 2)
            running_total += subtotal

        items_out.append(
            {
                "id": entry["id"],
                "code": entry.get("code"),
                "name": entry.get("name"),
                "quantity": qty,
                "uom": entry.get("uom"),
                "unit_price": unit_price,
                "subtotal": subtotal,
            }
        )

    payload: Dict[str, Any] = {
        "status": "ok",
        "item_count": len(items_out),
        "items": items_out,
        "running_total": round(running_total, 2),
        "currency": currency,
    }
    if unpriced_ids:
        payload["note"] = f"Running total excludes unpriced item(s): {', '.join(unpriced_ids)}."

    return enforce_char_limit(payload)


ALL_TOOLS = [search_products, get_product_details, add_to_shortlist, get_shortlist]
