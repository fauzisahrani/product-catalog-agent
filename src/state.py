"""Agent state schema and custom shortlist reducer."""

from __future__ import annotations

from typing import Annotated, Any, Dict, List, Optional
from typing_extensions import TypedDict

from langgraph.graph.message import add_messages


def _merge_item(
    merged: Dict[str, Dict[str, Any]],
    order: List[str],
    raw_item: Dict[str, Any],
) -> None:
    """Insert or merge a single shortlist item into `merged` preserving insertion order."""
    item_id = str(raw_item.get("id", "")).strip()
    if not item_id:
        return

    qty = int(raw_item.get("quantity", 1))
    if item_id in merged:
        existing_entry = dict(merged[item_id])
        existing_entry["quantity"] = int(existing_entry.get("quantity", 0)) + qty
        # Refresh metadata fields if provided
        for key in ("name", "code", "unit_price", "currency", "uom"):
            if raw_item.get(key) is not None:
                existing_entry[key] = raw_item[key]
        merged[item_id] = existing_entry
    else:
        entry = dict(raw_item)
        entry["id"] = item_id
        entry["quantity"] = qty
        merged[item_id] = entry
        order.append(item_id)


def add_shortlist_items(
    existing: Optional[List[Dict[str, Any]]],
    new_items: Optional[Any],
) -> List[Dict[str, Any]]:
    """Custom LangGraph reducer for the `shortlist` state key.

    Supports three behaviors:
    1. Replace/clear signal: if `new_items` is a dict with
       `{"action": "replace", "items": [...]}` or `{"replace": True, "items": [...]}`,
       clears the existing shortlist and resets it to the provided items.
    2. Append new items: items with an `id` not yet in `existing` are appended.
    3. Merge & sum quantities: items with an `id` already in `existing` have their
       quantities summed (`existing_qty + new_qty`).
    """
    if isinstance(new_items, dict) and (
        new_items.get("action") == "replace" or new_items.get("replace") is True
    ):
        base_items: List[Dict[str, Any]] = []
        incoming_raw = new_items.get("items") or []
    else:
        base_items = list(existing or [])
        if new_items is None:
            incoming_raw = []
        elif isinstance(new_items, list):
            incoming_raw = new_items
        elif isinstance(new_items, dict):
            incoming_raw = [new_items]
        else:
            incoming_raw = []

    merged: Dict[str, Dict[str, Any]] = {}
    order: List[str] = []

    for item in base_items:
        if isinstance(item, dict):
            _merge_item(merged, order, item)

    for item in incoming_raw:
        if isinstance(item, dict):
            _merge_item(merged, order, item)

    return [merged[item_id] for item_id in order]


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    selected_product: Optional[Dict[str, Any]]
    shortlist: Annotated[Optional[List[Dict[str, Any]]], add_shortlist_items]
