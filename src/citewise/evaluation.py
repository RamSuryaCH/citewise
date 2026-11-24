"""Retrieval metrics judged at the document (source) level."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RetrievalCase:
    """One evaluated query: the ranked source names returned and the expected source."""

    ranked_sources: Sequence[str]
    expected: str


def dedupe_sources(ranked: Iterable[str]) -> list[str]:
    """Keep the first occurrence of each source, preserving rank order."""
    seen: set[str] = set()
    unique: list[str] = []
    for source in ranked:
        if source not in seen:
            seen.add(source)
            unique.append(source)
    return unique


def hit_at_k(ranked_sources: Iterable[str], expected: str, k: int) -> bool:
    """True when the expected source appears in the top ``k`` distinct sources."""
    return expected in dedupe_sources(ranked_sources)[:k]


def reciprocal_rank(ranked_sources: Iterable[str], expected: str) -> float:
    """1 / rank of the expected source among distinct sources, or 0.0 if absent."""
    for rank, source in enumerate(dedupe_sources(ranked_sources), start=1):
        if source == expected:
            return 1.0 / rank
    return 0.0


def aggregate(results: Sequence[RetrievalCase], k: int = 5) -> dict[str, float]:
    """Mean hit@1, hit@k, and MRR over all cases. Empty input yields zeros."""
    if not results:
        return {"hit@1": 0.0, f"hit@{k}": 0.0, "mrr": 0.0}
    n = len(results)
    return {
        "hit@1": sum(hit_at_k(r.ranked_sources, r.expected, 1) for r in results) / n,
        f"hit@{k}": sum(hit_at_k(r.ranked_sources, r.expected, k) for r in results) / n,
        "mrr": sum(reciprocal_rank(r.ranked_sources, r.expected) for r in results) / n,
    }
