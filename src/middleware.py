"""Custom create_agent middleware for observability, state-context injection, and payload safety."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Awaitable, Callable

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain_core.messages import ToolMessage

from src.services import MAX_TOOL_OUTPUT_CHARS, truncate_text
from src.state import AgentState

logger = logging.getLogger(__name__)

_TRANSIENT_MARKERS = ("503", "429", "UNAVAILABLE", "RESOURCE_EXHAUSTED", "high demand")


def _is_transient_error(exc: Exception) -> bool:
    msg = str(exc)
    return any(marker in msg for marker in _TRANSIENT_MARKERS)


class CatalogAgentMiddleware(AgentMiddleware[AgentState, Any]):
    """Middleware wrapping model and tool calls for the product catalog agent.

    1. Injects a concise live state summary (`selected_product` and `shortlist` count)
       into `system_prompt` before each model call so the LLM stays grounded in state.
    2. Logs model call latency and message counts.
    3. Enforces the 2,000-character limit on tool responses as a safety net.
    """

    state_schema = AgentState

    def _enrich_request(self, request: ModelRequest) -> ModelRequest:
        state = request.state or {}
        selected = state.get("selected_product")
        shortlist = state.get("shortlist") or []

        selected_str = (
            f"{selected.get('id')} ({selected.get('name')})"
            if isinstance(selected, dict) and selected.get("id")
            else "None"
        )
        shortlist_str = f"{len(shortlist)} item(s)"
        state_note = (
            f"\n\n[Current Agent State]\n"
            f"- selected_product: {selected_str}\n"
            f"- shortlist: {shortlist_str}"
        )
        base_prompt = request.system_prompt or ""
        return request.override(system_prompt=f"{base_prompt}{state_note}")

    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelResponse:
        start = time.perf_counter()
        enriched = self._enrich_request(request)
        max_attempts = 4
        for attempt in range(1, max_attempts + 1):
            try:
                response = handler(enriched)
                break
            except Exception as exc:
                if attempt == max_attempts or not _is_transient_error(exc):
                    raise
                delay = 2 ** (attempt - 1)
                logger.warning("Transient model error (%s); retrying in %ds", exc, delay)
                time.sleep(delay)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        logger.info(
            "model_call sync messages=%d elapsed_ms=%.1f",
            len(request.messages),
            elapsed_ms,
        )
        return response

    async def awrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], Awaitable[ModelResponse]],
    ) -> ModelResponse:
        start = time.perf_counter()
        enriched = self._enrich_request(request)
        max_attempts = 4
        for attempt in range(1, max_attempts + 1):
            try:
                response = await handler(enriched)
                break
            except Exception as exc:
                if attempt == max_attempts or not _is_transient_error(exc):
                    raise
                delay = 2 ** (attempt - 1)
                logger.warning("Transient model error (%s); retrying in %ds", exc, delay)
                await asyncio.sleep(delay)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        logger.info(
            "model_call async messages=%d elapsed_ms=%.1f",
            len(request.messages),
            elapsed_ms,
        )
        return response

    @staticmethod
    def _guard_tool_result(result: Any) -> Any:
        if isinstance(result, ToolMessage) and isinstance(result.content, str):
            if len(result.content) > MAX_TOOL_OUTPUT_CHARS:
                return ToolMessage(
                    content=truncate_text(result.content, MAX_TOOL_OUTPUT_CHARS),
                    tool_call_id=result.tool_call_id,
                    name=result.name,
                    status=result.status,
                )
        return result

    def wrap_tool_call(self, request: Any, handler: Callable[[Any], Any]) -> Any:
        return self._guard_tool_result(handler(request))

    async def awrap_tool_call(
        self,
        request: Any,
        handler: Callable[[Any], Awaitable[Any]],
    ) -> Any:
        return self._guard_tool_result(await handler(request))
