"""Unit and integration tests for state reducer, truncation, tools, middleware, and create_agent flows."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any, List, Optional

import pytest
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.types import Command

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent import build_catalog_agent
from src.services import MAX_TOOL_OUTPUT_CHARS, HybridSearchEngine
from src.state import add_shortlist_items
from src.tools import add_to_shortlist, get_product_details, get_shortlist, search_products


class ScriptedToolChatModel(BaseChatModel):
    """Deterministic chat model that replays scripted AIMessages for offline agent testing."""

    responses: List[AIMessage]
    _idx: int = 0

    @property
    def _llm_type(self) -> str:
        return "scripted-tool-chat-model"

    def bind_tools(self, tools: Any, **kwargs: Any) -> "ScriptedToolChatModel":
        return self

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        msg = self.responses[self._idx]
        self._idx += 1
        return ChatResult(generations=[ChatGeneration(message=msg)])


def test_reducer_append_merge_and_replace() -> None:
    s1 = add_shortlist_items(
        None,
        [{"id": "P-0001", "name": "Hex Bolt M12x50", "unit_price": 1.2, "quantity": 2}],
    )
    assert len(s1) == 1
    assert s1[0]["quantity"] == 2

    # Merge & sum quantity for existing ID, append new ID
    s2 = add_shortlist_items(
        s1,
        [
            {"id": "P-0001", "name": "Hex Bolt M12x50", "unit_price": 1.2, "quantity": 3},
            {"id": "P-0011", "name": "PVC Cable 2.5mm", "unit_price": 45.0, "quantity": 1},
        ],
    )
    assert [item["id"] for item in s2] == ["P-0001", "P-0011"]
    assert s2[0]["quantity"] == 5
    assert s2[1]["quantity"] == 1

    # Replace signal
    s3 = add_shortlist_items(
        s2,
        {"action": "replace", "items": [{"id": "P-0024", "name": "MCB 63A", "unit_price": 20.0, "quantity": 4}]},
    )
    assert len(s3) == 1
    assert s3[0]["id"] == "P-0024"

    # Clear via replace=True
    s4 = add_shortlist_items(s3, {"replace": True, "items": []})
    assert s4 == []


def test_2000_char_limit_on_oversized_product_p0061() -> None:
    cmd = get_product_details.func(product_id="P-0061", tool_call_id="tc_1")
    assert isinstance(cmd, Command)
    msg_content = cmd.update["messages"][0].content
    assert len(msg_content) <= MAX_TOOL_OUTPUT_CHARS
    parsed = json.loads(msg_content)
    assert parsed["product"]["id"] == "P-0061"
    assert parsed["product"]["description"].endswith("...")


def test_hybrid_search_selected_clarification_and_no_results() -> None:
    # Exact SKU -> selected
    res_exact = asyncio.run(
        search_products.coroutine(query="FST-HB-M12X50", tool_call_id="tc_exact")
    )
    assert isinstance(res_exact, Command)
    assert res_exact.update["selected_product"]["id"] == "P-0001"

    # Ambiguous -> needs_clarification with <=5 candidates and <=2000 chars
    res_ambig = asyncio.run(
        search_products.coroutine(query="cable", tool_call_id="tc_ambig")
    )
    assert isinstance(res_ambig, str)
    assert len(res_ambig) <= MAX_TOOL_OUTPUT_CHARS
    parsed_ambig = json.loads(res_ambig)
    assert parsed_ambig["status"] == "needs_clarification"
    assert 1 <= len(parsed_ambig["candidates"]) <= 5

    # No results -> friendly message + categories
    res_none = asyncio.run(
        search_products.coroutine(query="zzzznonexistent999", tool_call_id="tc_none")
    )
    parsed_none = json.loads(res_none)
    assert parsed_none["status"] == "no_results"
    assert len(parsed_none["available_categories"]) == 10


def test_category_filter_works_in_hybrid_engine() -> None:
    engine = HybridSearchEngine()
    res = asyncio.run(engine.search_async("bolt", category="Electrical"))
    # All candidates (if any) must belong to Electrical
    for c in res.get("candidates", []):
        assert c["category"] == "Electrical"
    if "product" in res:
        assert res["product"]["category"] == "Electrical"


def test_error_handling_and_null_price_shortlist() -> None:
    # Invalid product ID
    bad_prod = json.loads(
        get_product_details.func(product_id="NOPE-999", tool_call_id="tc_bad")
    )
    assert bad_prod["status"] == "not_found"

    # Invalid quantity (0, negative, bool)
    for bad_qty in (0, -3, True):
        bad_add = json.loads(
            add_to_shortlist.func(product_id="P-0001", quantity=bad_qty, tool_call_id="tc_q")
        )
        assert bad_add["status"] == "invalid_quantity"

    # Empty shortlist
    empty_sl = json.loads(get_shortlist.func(state={"shortlist": []}))
    assert empty_sl["status"] == "empty"
    assert empty_sl["running_total"] == 0.0

    # Shortlist with null-price item (P-0053) + priced item (P-0001)
    sl = json.loads(
        get_shortlist.func(
            state={
                "shortlist": [
                    {"id": "P-0001", "code": "FST-HB-M12X50", "name": "Hex Bolt M12x50", "unit_price": 1.25, "currency": "MYR", "uom": "PCS", "quantity": 4},
                    {"id": "P-0053", "code": "PPE-BOOT-7", "name": "Safety Boots", "unit_price": None, "currency": "MYR", "uom": "PRS", "quantity": 1},
                ]
            }
        )
    )
    assert sl["status"] == "ok"
    assert sl["running_total"] == 5.0
    assert "P-0053" in sl["note"]


def test_create_agent_end_to_end_ainvoke() -> None:
    model = ScriptedToolChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "call_1",
                        "name": "add_to_shortlist",
                        "args": {"product_id": "P-0001", "quantity": 2},
                    }
                ],
            ),
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "call_2",
                        "name": "get_shortlist",
                        "args": {},
                    }
                ],
            ),
            AIMessage(content="Added 2 x Hex Bolt M12x50 to your shortlist."),
        ]
    )
    agent = build_catalog_agent(model=model)
    result = asyncio.run(
        agent.ainvoke(
            {"messages": [HumanMessage(content="Add 2 of P-0001 and show my shortlist.")]},
            config={"configurable": {"thread_id": "test-thread-1"}},
        )
    )
    assert result["shortlist"][0]["id"] == "P-0001"
    assert result["shortlist"][0]["quantity"] == 2
    assert "Hex Bolt" in result["messages"][-1].content
