# Product Catalog Research Agent

A LangChain (`1.0.4`) + LangGraph (`1.0.3`) Product Catalog Research Agent built on top of the `CatalogService` starter kit.

## Project Structure

- `catalog/` — Untouched starter kit service (`CatalogService`)
- `data/products.json` — Untouched 63-product catalog
- `eval/queries.json` — Untouched 20-query evaluation benchmark
- `eval/run_eval.py` & `eval/eval_results.json` — Baseline vs. tuned hybrid search evaluation
- `src/state.py` — `AgentState` (`TypedDict`) and `add_shortlist_items` custom reducer (append, merge/sum, replace)
- `src/services.py` — `HybridSearchEngine` (TF-IDF word/char + keyword + bonuses + confidence threshold) and `<= 2,000`-char payload formatter
- `src/tools.py` — `search_products` (`async`), `get_product_details`, `add_to_shortlist`, `get_shortlist` (`InjectedState`)
- `src/middleware.py` — `CatalogAgentMiddleware` (state context injection, latency logging, 2,000-char safety guard)
- `src/agent.py` — `create_agent` assembly and strict clarification system prompt
- `tests/` — `test_catalog_service.py` and `test_agent_flows.py`
- `scripts/generate_demos.py` & `demos/` — 3 multi-turn demo transcripts

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set at least one LLM API key (`OPENAI_API_KEY`, `GOOGLE_API_KEY`, or `ANTHROPIC_API_KEY`) for live LLM runs.

## Run Tests

```powershell
pytest tests -v
```

## Run Evaluation & Tuning

```powershell
python eval/run_eval.py
```

## Generate Demo Transcripts

```powershell
python scripts/generate_demos.py
```
