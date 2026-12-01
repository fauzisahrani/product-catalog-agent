"""Generate the 3 required multi-turn demo transcripts in demos/.

Uses the configured live LLM if an API key is present in .env / environment;
otherwise falls back to a deterministic scripted chat model so the full
create_agent graph, middleware, state reducer, and real tools still execute end-to-end.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any, List, Optional

from dotenv import load_dotenv
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent import build_catalog_agent, resolve_chat_model


class DemoScriptedChatModel(BaseChatModel):
    """Offline fallback chat model that emits tool calls and summarizes real tool outputs."""

    turn_plans: List[List[AIMessage]]
    _flat_idx: int = 0

    @property
    def _llm_type(self) -> str:
        return "demo-scripted-chat-model"

    def bind_tools(self, tools: Any, **kwargs: Any) -> "DemoScriptedChatModel":
        return self

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        flat = [msg for turn in self.turn_plans for msg in turn]
        template = flat[self._flat_idx]
        self._flat_idx += 1

        # If the template content uses "{last_tool_json}", format with the actual tool output
        if isinstance(template.content, str) and "{last_tool_" in template.content:
            last_tool = next(
                (m for m in reversed(messages) if isinstance(m, ToolMessage)),
                None,
            )
            data = json.loads(last_tool.content) if last_tool else {}
            if "{last_tool_question}" in template.content:
                content = data.get("question", json.dumps(data, indent=2))
            elif "{last_tool_detail}" in template.content:
                p = data.get("product", {})
                content = (
                    f"Here are the details for **{p.get('name')}** (`{p.get('id')}`, SKU `{p.get('code')}`):\n"
                    f"- **Category:** {p.get('category')}\n"
                    f"- **Price:** {p.get('price')} {p.get('currency')} per {p.get('uom')}\n"
                    f"- **Stock:** {p.get('stock')}\n"
                    f"- **Description:** {p.get('description')}"
                )
            elif "{last_tool_shortlist}" in template.content:
                lines = ["Here is your current shortlist:"]
                for item in data.get("items", []):
                    lines.append(
                        f"- {item['name']} (`{item['id']}`): {item['quantity']} {item.get('uom')} "
                        f"× {item['unit_price']} {data.get('currency')} = {item['subtotal']} {data.get('currency')}"
                    )
                lines.append(f"**Running Total:** {data.get('running_total')} {data.get('currency')}")
                content = "\n".join(lines)
            elif "{last_tool_message}" in template.content:
                content = data.get("message", json.dumps(data))
            else:
                content = json.dumps(data, indent=2)
            msg = AIMessage(content=content)
        else:
            msg = template

        return ChatResult(generations=[ChatGeneration(message=msg)])


def _extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            b.get("text", "")
            for b in content
            if isinstance(b, dict) and b.get("type") == "text"
        ]
        return "\n".join(p for p in parts if p)
    return str(content)


def _has_live_api_key() -> bool:
    load_dotenv()
    return any(
        bool(os.getenv(k))
        for k in ("OPENAI_API_KEY", "GOOGLE_API_KEY", "ANTHROPIC_API_KEY")
    )


async def run_transcript(
    title: str,
    user_turns: List[str],
    fallback_plan: List[List[AIMessage]],
    thread_id: str,
) -> str:
    live = _has_live_api_key()
    model: BaseChatModel = (
        resolve_chat_model() if live else DemoScriptedChatModel(turn_plans=fallback_plan)
    )
    mode_label = "Live LLM" if live else "Offline Deterministic Graph Execution (no API key in .env)"
    agent = build_catalog_agent(model=model)

    lines = [
        f"# {title}",
        "",
        f"> **Execution Mode:** {mode_label}",
        "",
    ]

    seen_count = 0
    for turn_num, user_text in enumerate(user_turns, start=1):
        lines.append(f"## Turn {turn_num}")
        lines.append(f"**User:** {user_text}")
        lines.append("")

        result = await agent.ainvoke(
            {"messages": [HumanMessage(content=user_text)]},
            config={"configurable": {"thread_id": thread_id}},
        )
        all_msgs = result["messages"]
        new_msgs = all_msgs[seen_count:]
        seen_count = len(all_msgs)

        for m in new_msgs:
            if isinstance(m, AIMessage) and m.tool_calls:
                for tc in m.tool_calls:
                    lines.append(
                        f"- **Tool Call:** `{tc['name']}({json.dumps(tc['args'])})`"
                    )
            elif isinstance(m, ToolMessage):
                lines.append(f"- **Tool Output (`{m.name or 'tool'}`):**")
                lines.append("  ```json")
                lines.append(f"  {m.content}")
                lines.append("  ```")
            elif isinstance(m, AIMessage) and m.content:
                lines.append("")
                lines.append(f"**Assistant:**\n{_extract_text(m.content)}")
                lines.append("")

        lines.append(
            f"**State Snapshot:** `selected_product`="
            f"`{(result.get('selected_product') or {}).get('id')}`, "
            f"`shortlist_count`=`{len(result.get('shortlist') or [])}`"
        )
        lines.append("")

    return "\n".join(lines)


async def main() -> None:
    demos_dir = ROOT / "demos"
    demos_dir.mkdir(exist_ok=True)

    # Demo 1: Ambiguous Search -> Clarification (tool-owned) -> Selection -> get_product_details
    demo1 = await run_transcript(
        title="Demo 1 — Ambiguous Search & Tool-Owned Clarification Flow",
        user_turns=[
            "I'm looking for a cable.",
            "I'll go with P-0011.",
        ],
        fallback_plan=[
            [
                AIMessage(
                    content="",
                    tool_calls=[{"id": "d1_c1", "name": "search_products", "args": {"query": "cable"}}],
                ),
                AIMessage(content="{last_tool_question}"),
            ],
            [
                AIMessage(
                    content="",
                    tool_calls=[{"id": "d1_c2", "name": "get_product_details", "args": {"product_id": "P-0011"}}],
                ),
                AIMessage(content="{last_tool_detail}"),
            ],
        ],
        thread_id="demo-1",
    )
    (demos_dir / "demo_1_ambiguous_search.md").write_text(demo1, encoding="utf-8")

    # Demo 2: Multi-Turn Shortlist with quantity merging & running total
    demo2 = await run_transcript(
        title="Demo 2 — Multi-Turn Shortlist & Quantity Merging",
        user_turns=[
            "Add 2 of P-0001 to my shortlist.",
            "Actually, add 3 more of P-0001 and 1 of P-0011.",
            "Show me my shortlist and total.",
        ],
        fallback_plan=[
            [
                AIMessage(
                    content="",
                    tool_calls=[{"id": "d2_c1", "name": "add_to_shortlist", "args": {"product_id": "P-0001", "quantity": 2}}],
                ),
                AIMessage(content="{last_tool_message}"),
            ],
            [
                AIMessage(
                    content="",
                    tool_calls=[
                        {"id": "d2_c2", "name": "add_to_shortlist", "args": {"product_id": "P-0001", "quantity": 3}},
                        {"id": "d2_c3", "name": "add_to_shortlist", "args": {"product_id": "P-0011", "quantity": 1}},
                    ],
                ),
                AIMessage(content="Added 3 more of P-0001 and 1 of P-0011 to your shortlist."),
            ],
            [
                AIMessage(
                    content="",
                    tool_calls=[{"id": "d2_c4", "name": "get_shortlist", "args": {}}],
                ),
                AIMessage(content="{last_tool_shortlist}"),
            ],
        ],
        thread_id="demo-2",
    )
    (demos_dir / "demo_2_multi_turn_shortlist.md").write_text(demo2, encoding="utf-8")

    # Demo 3: Graceful Error Handling (invalid quantity & nonexistent product ID)
    demo3 = await run_transcript(
        title="Demo 3 — Graceful Error Handling",
        user_turns=[
            "Add -2 of P-0001 to my shortlist.",
            "Can you get details for product P-9999?",
        ],
        fallback_plan=[
            [
                AIMessage(
                    content="",
                    tool_calls=[{"id": "d3_c1", "name": "add_to_shortlist", "args": {"product_id": "P-0001", "quantity": -2}}],
                ),
                AIMessage(content="{last_tool_message}"),
            ],
            [
                AIMessage(
                    content="",
                    tool_calls=[{"id": "d3_c2", "name": "get_product_details", "args": {"product_id": "P-9999"}}],
                ),
                AIMessage(content="{last_tool_message}"),
            ],
        ],
        thread_id="demo-3",
    )
    (demos_dir / "demo_3_error_handling.md").write_text(demo3, encoding="utf-8")
    print("Generated all 3 demo transcripts in demos/.")


if __name__ == "__main__":
    asyncio.run(main())
