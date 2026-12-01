"""Product Catalog Research Agent assembly using langchain.agents.create_agent."""

from __future__ import annotations

import os
from typing import Any, Optional

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models.chat_models import BaseChatModel
from langgraph.checkpoint.memory import MemorySaver

from src.middleware import CatalogAgentMiddleware
from src.state import AgentState
from src.tools import ALL_TOOLS

SYSTEM_PROMPT = """You are a helpful, precise Product Catalog Research Assistant.

Follow these strict rules:
1. Search & Clarification:
   - Always use `search_products` to look up products by name, SKU/code, or description.
   - If `search_products` returns `status: "needs_clarification"`, present ONLY the exact choices and question returned by the tool.
   - NEVER invent or add extra follow-up questions of your own (e.g., do NOT ask about budget, voltage, material, or preferences).
   - Once the user selects one of the presented choices, immediately call `get_product_details` for that `product_id`.
2. Grounded Product IDs:
   - NEVER invent, guess, or fabricate a `product_id`. Only pass a `product_id` to `get_product_details` or `add_to_shortlist` if it came from `search_products`, `get_product_details`, `[Current Agent State]`, or was explicitly typed by the user.
3. Shortlist & Totals:
   - Use `add_to_shortlist` to add a product with a positive integer quantity.
   - Always use `get_shortlist` to display the shortlist and running total—never calculate totals from memory.
4. Error Handling:
   - If a tool returns `not_found`, `invalid_quantity`, or `no_results`, explain the issue clearly to the user and suggest valid next steps without fabricating product data.
"""


def resolve_chat_model(model_name: Optional[str] = None) -> BaseChatModel:
    """Instantiate a chat model from environment variables (.env supported)."""
    load_dotenv()
    explicit = model_name or os.getenv("LLM_MODEL", "").strip()

    if explicit:
        lower = explicit.lower()
        if lower.startswith("gemini"):
            from langchain_google_genai import ChatGoogleGenerativeAI

            return ChatGoogleGenerativeAI(model=explicit, temperature=0)
        if lower.startswith("claude"):
            from langchain_anthropic import ChatAnthropic

            return ChatAnthropic(model=explicit, temperature=0)
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=explicit, temperature=0)

    if os.getenv("OPENAI_API_KEY"):
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model="gpt-4o-mini", temperature=0)
    if os.getenv("GOOGLE_API_KEY"):
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)
    if os.getenv("ANTHROPIC_API_KEY"):
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(model="claude-3-5-sonnet-latest", temperature=0)

    raise RuntimeError(
        "No LLM API key found. Set OPENAI_API_KEY, GOOGLE_API_KEY, or ANTHROPIC_API_KEY in .env."
    )


def build_catalog_agent(
    model: Optional[BaseChatModel | str] = None,
    *,
    checkpointer: Optional[Any] = None,
) -> Any:
    """Build and compile the Product Catalog Research Agent via `langchain.agents.create_agent`."""
    resolved_model = (
        model if isinstance(model, BaseChatModel) else resolve_chat_model(model)
    )
    return create_agent(
        model=resolved_model,
        tools=ALL_TOOLS,
        system_prompt=SYSTEM_PROMPT,
        middleware=[CatalogAgentMiddleware()],
        state_schema=AgentState,
        checkpointer=checkpointer if checkpointer is not None else MemorySaver(),
        name="product_catalog_agent",
    )
