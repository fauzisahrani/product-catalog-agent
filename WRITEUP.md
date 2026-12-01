# Technical Write-Up: Product Catalog Research Agent

## a. Scoring Formula & Payload Truncation

### Hybrid Scoring Formula
In `src/services.py` (`HybridSearchEngine`), each candidate product $p$ is scored against query $q$ using:

$$S_{\text{total}}(q, p) = w_{\text{sem}} \cdot S_{\text{sem}}(q, p) + w_{\text{kw}} \cdot S_{\text{kw}}(q, p) + B_{\text{exact}}(q, p) + B_{\text{overlap}}(q, p)$$

- **Semantic Score ($S_{\text{sem}}$, tuned weight $w_{\text{sem}} = 0.65$):** Combines two local TF-IDF cosine similarities (`0.65 * word_ngram(1,2) + 0.35 * char_wb_ngram(3,5)`), with product `name` repeated twice in the indexed document so title terms outweigh long descriptions.
- **Keyword Score ($S_{\text{kw}}$, tuned weight $w_{\text{kw}} = 0.35$):** Combines query token overlap ratio across `name`, `code`, `category`, and `description` (`0.60`), inverse rank from `CatalogService.search_async` (`0.40`), and a `+0.25` boost (capped at `1.0`) for normalized substring matches in `code` or `name`.
- **Exact / Substring Bonus ($B_{\text{exact}}$):** `+0.35` if normalized `query == code` or `query == name`; `+0.20` if normalized `query` is a substring of `code` or `name`.
- **Dual-Strategy Overlap Bonus ($B_{\text{overlap}}$):** `+0.10` when both $S_{\text{sem}} > 0.05$ and $S_{\text{kw}} > 0.0$.
- **Confidence Threshold ($\tau = 0.62$, margin $\delta = 0.08$):** Auto-selects `selected_product` only when $S_{\text{total}} \ge 0.62$ and either the top hit leads #2 by $\ge 0.08$ or is an exact normalized SKU match. Otherwise, `search_products` returns top 5 candidates with `status: "needs_clarification"`.

**Trade-off & Failure Modes:** Local TF-IDF + character n-grams is fast, deterministic, and offline-capable, but it cannot bridge zero-overlap synonyms or brand abbreviations (e.g., `"elcb"`, `"wd40"`, `"disposable hand protection"`). Conversely, auto-select can misfire if a user types a short generic term that happens to be an exact substring of one product's `name` while intending a broader family (mitigated partly by requiring a `0.08` margin over #2).

### 2,000-Character Payload Truncation
`data/products.json` contains `P-0061` ("Gate Valve 50mm"), whose `description` alone is 3,635 characters (3,808 characters serialized JSON). In `src/services.py`:
- `format_product_for_llm()` preserves all structured decision fields (`id`, `code`, `name`, `category`, `price`, `currency`, `uom`, `stock`) and deterministically truncates `description` (450 chars for selected search hits, 550 chars for `get_product_details`, 140 chars for clarification candidates).
- `enforce_char_limit()` serializes the response and, if `len(json) > 2000`, progressively trims candidate descriptions (`120 -> 60 -> 0` chars), then candidate count, and finally single-product description length. `CatalogAgentMiddleware` also guards `ToolMessage.content` as a belt-and-suspenders check.

---

## b. `CatalogService` Verification

Before building any agent logic, I wrote and ran `tests/test_catalog_service.py` against `catalog/service.py` and `data/products.json`:

1. **`category` filter bug in `CatalogService.search()` / `search_async()`:** Inspecting `catalog/service.py` lines 120–129 showed that `search()` filters `rows` by `category` for debug logging, then calls `self._index.lookup(query)` on the unfiltered catalog. Verified via `test_bug_search_category_filter_is_ignored`: `svc.search("hex bolt", category="Electrical")` returns non-Electrical items. **Mitigation:** `HybridSearchEngine._score_all()` applies case-insensitive `category` filtering itself after fetching `search_async` hits.
2. **Legacy pagination clamping:** Verified via `test_quirk_legacy_pagination_clamps_out_of_range_offset`: `CatalogService(page_mode="legacy")` clamps out-of-range offsets to the final page instead of returning `[]`.
3. **Data anomalies in `data/products.json`** (verified via `test_data_quirks_in_products_json`):
   - **Oversized row:** `P-0061` is 3,808 characters serialized.
   - **Null prices:** `P-0053` and `0090012` have `price: null` (handled in `get_shortlist` by excluding them from numeric summation and returning an explicit `note` rather than crashing).
   - **Null / zero stock:** `P-0008` has `stock: null`; `P-0028` has `stock: 0`.
   - **Legacy IDs & trailing whitespace:** `0090012` and `0090013` do not follow the `P-XXXX` format, and `P-0011` has a trailing space in `code` (`"CBL-PVC-25 "`), handled via `_normalize_text()`.

---

## c. Evaluation Numbers (`eval/queries.json`)

Evaluated via `eval/run_eval.py` (saved in `eval/eval_results.json`):

- **Baseline Run (`w_sem=0.25, w_kw=0.75`):** **Top-1 Accuracy = `10/20` (50.0%)**
  - Failing queries (10):
    1. `"armoured cable 6mm"` (expected `P-0022`, got `P-0013`)
    2. `"TORQMAX"` (expected `P-0043`, got `P-0042`)
    3. `"wd40"` (expected `P-0055`, got `None`)
    4. `"elcb"` (expected `P-0026`, got `None`)
    5. `"hard hat with vents"` (expected `P-0049`, got `P-0016`)
    6. `"rust loosener can"` (expected `P-0055`, got `P-0061`)
    7. `"disposable hand protection"` (expected `P-0050`, got `P-0029`)
    8. `"fluorescent worker jacket"` (expected `P-0052`, got `None`)
    9. `"spike arrestor for switchboard"` (expected `P-0029`, got `P-0002`)
    10. `"dynabolt"` (expected `P-0007`, got `None`)

- **Single Tuning Change:** Shifted hybrid weights `(w_sem, w_kw)` from `(0.25, 0.75)` to `(0.65, 0.35)`.
- **Tuned Run (`w_sem=0.65, w_kw=0.35`):** **Top-1 Accuracy = `11/20` (55.0%)**
  - Rescued `"hard hat with vents"` (`P-0049`), because character/word n-gram TF-IDF matched `"vents"`/`"ventilated"` and `"hard hat"`/`"helmet"` context better than naive keyword overlap.
  - Failing queries (9): `"armoured cable 6mm"`, `"TORQMAX"`, `"wd40"`, `"elcb"`, `"rust loosener can"`, `"disposable hand protection"`, `"fluorescent worker jacket"`, `"spike arrestor for switchboard"`, `"dynabolt"`.

---

## d. Hallucinated `product_id` Guardrail Analysis

What stops the agent from calling `add_to_shortlist` with an invented `product_id`?
1. **Catalog Existence Gate (Hard Enforcement):** `add_to_shortlist` calls `_engine.get_product(product_id)` and rejects any ID not present in `data/products.json` with `status: "not_found"`, preventing non-existent IDs from ever entering `AgentState["shortlist"]`.
2. **System Prompt + Middleware State Injection (Soft Guidance):** `SYSTEM_PROMPT` instructs the model to only use IDs from tool outputs or user input, and `CatalogAgentMiddleware` injects `[Current Agent State]` (`selected_product` and `shortlist` count) into each model request.
3. **Remaining Loophole (Candid Assessment):** Nothing in the tool signature *mechanically* prevents the LLM from guessing a **valid-format existing ID** (e.g., `P-0005`) that exists in `products.json` even if it was never returned by `search_products` or `get_product_details` in the current conversation. Closing that loophole would require tracking a `seen_product_ids` set in `AgentState` (updated by `search_products` / `get_product_details`) and rejecting `add_to_shortlist` calls whose `product_id` is neither in `seen_product_ids` nor explicitly present in the user's message.

---

## e. Future Improvement

Replace the local TF-IDF `S_sem` scorer in `HybridSearchEngine` with **dense semantic embeddings** (e.g., a compact local `sentence-transformers` model such as `BAAI/bge-small-en-v1.5` or `all-MiniLM-L6-v2` cached at startup) paired with a lightweight domain synonym map (e.g., `elcb -> rccb / earth leakage`, `wd40 -> penetrating oil`, `dynabolt -> sleeve anchor`). That directly addresses 8 of the 9 remaining `eval/queries.json` failures where lexical TF-IDF has zero token overlap with the catalog text.
