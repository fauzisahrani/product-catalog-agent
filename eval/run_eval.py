"""Evaluation and before/after tuning script against eval/queries.json."""

from __future__ import annotations

import asyncio
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.services import HybridSearchEngine, ScoringConfig


async def evaluate_config(
    engine: HybridSearchEngine,
    queries: List[Dict[str, str]],
    config: ScoringConfig,
) -> Dict[str, Any]:
    """Evaluate a ScoringConfig on all 20 queries and return Top-1 metrics."""
    passed = 0
    failing_queries: List[Dict[str, Any]] = []
    per_query: List[Dict[str, Any]] = []

    for row in queries:
        query = row["query"]
        expected_id = row["expected_id"]

        catalog_hits = await engine.catalog.search_async(query, limit=len(engine._products))
        ranked = engine._score_all(query, catalog_hits, config=config)

        if ranked:
            top1 = ranked[0]
            actual_id = top1["product"]["id"]
            actual_name = top1["product"]["name"]
            top1_score = top1["score"]
        else:
            actual_id = None
            actual_name = None
            top1_score = 0.0

        is_hit = actual_id == expected_id
        if is_hit:
            passed += 1
        else:
            failing_queries.append(
                {
                    "query": query,
                    "expected_id": expected_id,
                    "actual_top1_id": actual_id,
                    "actual_top1_name": actual_name,
                    "top1_score": top1_score,
                }
            )

        per_query.append(
            {
                "query": query,
                "expected_id": expected_id,
                "actual_top1_id": actual_id,
                "actual_top1_name": actual_name,
                "top1_score": top1_score,
                "passed": is_hit,
            }
        )

    total = len(queries)
    return {
        "config": asdict(config),
        "top1_correct": passed,
        "total_queries": total,
        "top1_accuracy": f"{passed}/{total}",
        "top1_rate": round(passed / total, 4) if total else 0.0,
        "failing_query_names": [f["query"] for f in failing_queries],
        "failing_queries": failing_queries,
        "per_query": per_query,
    }


async def main() -> None:
    queries_path = ROOT / "eval" / "queries.json"
    queries = json.loads(queries_path.read_text(encoding="utf-8"))
    engine = HybridSearchEngine()

    # Run 1: Baseline (keyword-heavy weighting: w_sem=0.25, w_kw=0.75)
    baseline_cfg = ScoringConfig(
        w_sem=0.25,
        w_kw=0.75,
        exact_match_bonus=0.35,
        substring_match_bonus=0.20,
        overlap_bonus=0.10,
        confidence_threshold=0.62,
    )
    baseline = await evaluate_config(engine, queries, baseline_cfg)

    # Run 2: One deliberate tuning change -> shift semantic/keyword weight balance
    # from (0.25, 0.75) to (0.65, 0.35) so character & word n-gram TF-IDF
    # can rescue partial/morphological/synonym queries where naive keyword overlap misses.
    tuned_cfg = ScoringConfig(
        w_sem=0.65,
        w_kw=0.35,
        exact_match_bonus=0.35,
        substring_match_bonus=0.20,
        overlap_bonus=0.10,
        confidence_threshold=0.62,
    )
    tuned = await evaluate_config(engine, queries, tuned_cfg)

    results = {
        "tuning_change": (
            "Shifted hybrid weight balance (w_sem, w_kw) from (0.25, 0.75) to (0.65, 0.35)."
        ),
        "baseline": baseline,
        "tuned": tuned,
    }

    out_path = ROOT / "eval" / "eval_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print(f"Baseline Top-1: {baseline['top1_accuracy']}")
    print("Baseline failing queries:", baseline["failing_query_names"])
    print(f"Tuned Top-1:    {tuned['top1_accuracy']}")
    print("Tuned failing queries:   ", tuned["failing_query_names"])


if __name__ == "__main__":
    asyncio.run(main())
