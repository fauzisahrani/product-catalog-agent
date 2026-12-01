"""Catalog wrapper, hybrid search engine, and 2,000-character payload formatter."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from catalog import CatalogService, ProductNotFound

MAX_TOOL_OUTPUT_CHARS = 2000
_TOKEN_RE = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")


@dataclass(frozen=True)
class ScoringConfig:
    """Configurable parameters for the hybrid search scoring formula.

    S_total(q, p) = w_sem * S_sem + w_kw * S_kw + exact_bonus + overlap_bonus
    """

    w_sem: float = 0.65
    w_kw: float = 0.35
    exact_match_bonus: float = 0.35
    substring_match_bonus: float = 0.20
    overlap_bonus: float = 0.10
    confidence_threshold: float = 0.62
    margin_threshold: float = 0.08
    min_score_floor: float = 0.06


def _normalize_text(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall(text.lower())


def truncate_text(text: Optional[str], max_len: int) -> str:
    """Deterministically truncate text to `max_len` characters."""
    if not text:
        return ""
    clean = " ".join(text.split())
    if len(clean) <= max_len:
        return clean
    if max_len <= 3:
        return clean[:max_len]
    return clean[: max_len - 3].rstrip() + "..."


def format_product_for_llm(
    row: Dict[str, Any],
    *,
    desc_limit: int = 240,
    include_description: bool = True,
) -> Dict[str, Any]:
    """Prune and truncate a raw product row to keep tool payloads compact."""
    formatted: Dict[str, Any] = {
        "id": row["id"],
        "code": row["code"],
        "name": row["name"],
        "category": row["category"],
        "price": row.get("price"),
        "currency": row.get("currency", "MYR"),
        "uom": row.get("uom"),
        "stock": row.get("stock"),
    }
    if include_description:
        formatted["description"] = truncate_text(row.get("description", ""), desc_limit)
    return formatted


def enforce_char_limit(
    payload: Dict[str, Any],
    max_chars: int = MAX_TOOL_OUTPUT_CHARS,
) -> str:
    """Serialize `payload` to JSON guaranteed to be <= `max_chars` characters."""
    serialized = json.dumps(payload, ensure_ascii=False)
    if len(serialized) <= max_chars:
        return serialized

    # Make a shallow copy of mutable structures before trimming
    trimmed = dict(payload)

    # Step 1: Trim candidate descriptions if candidates list exists
    if isinstance(trimmed.get("candidates"), list):
        for desc_len in (120, 60, 0):
            new_cands = []
            for c in trimmed["candidates"]:
                c_copy = dict(c)
                if desc_len == 0:
                    c_copy.pop("description", None)
                elif "description" in c_copy:
                    c_copy["description"] = truncate_text(c_copy["description"], desc_len)
                new_cands.append(c_copy)
            trimmed["candidates"] = new_cands
            serialized = json.dumps(trimmed, ensure_ascii=False)
            if len(serialized) <= max_chars:
                return serialized

        # Step 2: Reduce candidate count if still over limit
        while len(trimmed["candidates"]) > 1:
            trimmed["candidates"] = trimmed["candidates"][:-1]
            serialized = json.dumps(trimmed, ensure_ascii=False)
            if len(serialized) <= max_chars:
                return serialized

    # Step 3: Trim product description if single product dict exists
    if isinstance(trimmed.get("product"), dict):
        prod = dict(trimmed["product"])
        for desc_len in (300, 150, 60, 0):
            if desc_len == 0:
                prod.pop("description", None)
            elif "description" in prod:
                prod["description"] = truncate_text(prod["description"], desc_len)
            trimmed["product"] = prod
            serialized = json.dumps(trimmed, ensure_ascii=False)
            if len(serialized) <= max_chars:
                return serialized

    # Step 4: Last-resort hard slice on a minimal error/summary envelope
    if len(serialized) > max_chars:
        fallback = {
            "status": trimmed.get("status", "ok"),
            "message": truncate_text(str(trimmed.get("message", "Response truncated.")), max_chars - 80),
        }
        serialized = json.dumps(fallback, ensure_ascii=False)[:max_chars]

    return serialized


class HybridSearchEngine:
    """Hybrid semantic (word + char TF-IDF) + keyword search engine over CatalogService."""

    def __init__(
        self,
        catalog_service: Optional[CatalogService] = None,
        config: Optional[ScoringConfig] = None,
    ) -> None:
        self.catalog = catalog_service or CatalogService()
        self.config = config or ScoringConfig()
        self._products: List[Dict[str, Any]] = self.catalog.all_products()
        self._by_id: Dict[str, Dict[str, Any]] = {p["id"]: p for p in self._products}

        # Build dual TF-IDF indices: word n-grams + character n-grams
        # Repeat name twice to weight product title higher than long boilerplate descriptions.
        docs = [
            f"{p['name']} {p['name']} {p['code']} {p['category']} {p.get('description', '')}"
            for p in self._products
        ]
        self._word_vectorizer = TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            sublinear_tf=True,
            token_pattern=r"(?u)\b[a-zA-Z0-9.]+\b",
        )
        self._word_matrix = self._word_vectorizer.fit_transform(docs)

        self._char_vectorizer = TfidfVectorizer(
            lowercase=True,
            analyzer="char_wb",
            ngram_range=(3, 5),
            sublinear_tf=True,
        )
        self._char_matrix = self._char_vectorizer.fit_transform(docs)

        self._row_tokens: Dict[str, set[str]] = {
            p["id"]: set(_tokenize(f"{p['name']} {p['code']} {p['category']} {p.get('description', '')}"))
            for p in self._products
        }

    def _compute_semantic_scores(self, query: str) -> List[float]:
        q_word = self._word_vectorizer.transform([query])
        q_char = self._char_vectorizer.transform([query])
        word_sims = cosine_similarity(q_word, self._word_matrix).flatten()
        char_sims = cosine_similarity(q_char, self._char_matrix).flatten()
        return [float(0.65 * w + 0.35 * c) for w, c in zip(word_sims, char_sims)]

    def _compute_keyword_scores(
        self,
        query: str,
        catalog_hits: List[Dict[str, Any]],
    ) -> Dict[str, float]:
        q_tokens = set(_tokenize(query))
        q_lower = query.strip().lower()
        q_norm = _normalize_text(query)

        # Rank boost from CatalogService's own keyword backend
        catalog_rank_scores: Dict[str, float] = {}
        total_hits = len(catalog_hits)
        for idx, hit in enumerate(catalog_hits):
            catalog_rank_scores[hit["id"]] = (total_hits - idx) / max(1, total_hits)

        kw_scores: Dict[str, float] = {}
        for p in self._products:
            pid = p["id"]
            if not q_tokens:
                kw_scores[pid] = 0.0
                continue
            overlap_ratio = len(q_tokens & self._row_tokens[pid]) / len(q_tokens)
            cat_score = catalog_rank_scores.get(pid, 0.0)
            code_norm = _normalize_text(p["code"])
            name_norm = _normalize_text(p["name"])

            score = 0.60 * overlap_ratio + 0.40 * cat_score
            if q_norm and (q_norm in code_norm or q_norm in name_norm):
                score = min(1.0, score + 0.25)
            elif q_lower and (q_lower in p["code"].lower() or q_lower in p["name"].lower()):
                score = min(1.0, score + 0.25)
            kw_scores[pid] = min(1.0, score)
        return kw_scores

    def _score_all(
        self,
        query: str,
        catalog_hits: List[Dict[str, Any]],
        *,
        category: Optional[str] = None,
        config: Optional[ScoringConfig] = None,
    ) -> List[Dict[str, Any]]:
        cfg = config or self.config
        q_clean = query.strip()
        if not q_clean:
            return []

        sem_scores = self._compute_semantic_scores(q_clean)
        kw_scores = self._compute_keyword_scores(q_clean, catalog_hits)

        q_lower = q_clean.lower()
        q_norm = _normalize_text(q_clean)

        ranked: List[Dict[str, Any]] = []
        for idx, product in enumerate(self._products):
            if category and product["category"].lower() != category.strip().lower():
                continue

            pid = product["id"]
            s_sem = sem_scores[idx]
            s_kw = kw_scores.get(pid, 0.0)

            code_lower = product["code"].lower()
            name_lower = product["name"].lower()
            code_norm = _normalize_text(product["code"])
            name_norm = _normalize_text(product["name"])

            exact_bonus = 0.0
            if q_lower == code_lower or q_lower == name_lower or (q_norm and q_norm == code_norm):
                exact_bonus = cfg.exact_match_bonus
            elif (q_lower and (q_lower in code_lower or q_lower in name_lower)) or (
                q_norm and (q_norm in code_norm or q_norm in name_norm)
            ):
                exact_bonus = cfg.substring_match_bonus

            overlap_bonus = cfg.overlap_bonus if (s_sem > 0.05 and s_kw > 0.0) else 0.0
            total_score = cfg.w_sem * s_sem + cfg.w_kw * s_kw + exact_bonus + overlap_bonus

            if total_score >= cfg.min_score_floor:
                ranked.append(
                    {
                        "product": product,
                        "score": round(total_score, 4),
                        "s_sem": round(s_sem, 4),
                        "s_kw": round(s_kw, 4),
                        "exact_bonus": round(exact_bonus, 4),
                        "overlap_bonus": round(overlap_bonus, 4),
                    }
                )

        ranked.sort(key=lambda item: (-item["score"], item["product"]["id"]))
        return ranked

    async def search_async(
        self,
        query: str,
        *,
        category: Optional[str] = None,
        top_k: int = 5,
        config: Optional[ScoringConfig] = None,
    ) -> Dict[str, Any]:
        """Run hybrid search asynchronously using CatalogService.search_async."""
        cfg = config or self.config
        # Note: CatalogService.search(category=...) has a bug where category is ignored,
        # so we fetch unfiltered hits from search_async and apply category filtering in _score_all.
        catalog_hits = await self.catalog.search_async(query, limit=len(self._products))
        ranked = self._score_all(query, catalog_hits, category=category, config=cfg)

        if not ranked:
            return {
                "status": "no_results",
                "query": query,
                "message": (
                    f"No products matched '{query}'. Try a broader term or browse one of these "
                    f"categories: {', '.join(self.catalog.list_categories())}."
                ),
                "available_categories": self.catalog.list_categories(),
                "candidates": [],
            }

        top = ranked[0]
        second_score = ranked[1]["score"] if len(ranked) > 1 else 0.0
        margin = top["score"] - second_score

        is_exact_code = _normalize_text(query) == _normalize_text(top["product"]["code"])
        is_confident = top["score"] >= cfg.confidence_threshold and (
            len(ranked) == 1 or margin >= cfg.margin_threshold or is_exact_code
        )

        if is_confident:
            return {
                "status": "selected",
                "query": query,
                "confidence": top["score"],
                "product": format_product_for_llm(top["product"], desc_limit=450),
                "message": (
                    f"Found high-confidence match: {top['product']['name']} "
                    f"({top['product']['id']}, SKU {top['product']['code']})."
                ),
            }

        top_candidates = ranked[:top_k]
        formatted_candidates = []
        for idx, item in enumerate(top_candidates, start=1):
            entry = format_product_for_llm(item["product"], desc_limit=140)
            entry["rank"] = idx
            entry["score"] = item["score"]
            formatted_candidates.append(entry)

        option_lines = [
            f"{c['rank']}. {c['name']} (ID: {c['id']}, SKU: {c['code']}, "
            f"Price: {c['price']} {c['currency']})"
            for c in formatted_candidates
        ]
        clarification_prompt = (
            f"Multiple products matched '{query}'. Which product would you like?\n"
            + "\n".join(option_lines)
        )
        return {
            "status": "needs_clarification",
            "query": query,
            "question": clarification_prompt,
            "candidates": formatted_candidates,
        }

    def get_product(self, product_id: str) -> Dict[str, Any]:
        """Fetch product by ID, raising ProductNotFound if absent."""
        return self.catalog.get_product(product_id)

    def list_categories(self) -> List[str]:
        return self.catalog.list_categories()
