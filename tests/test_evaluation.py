import pytest

from citewise.evaluation import (
    RetrievalCase,
    aggregate,
    dedupe_sources,
    hit_at_k,
    reciprocal_rank,
)


def test_dedupe_keeps_first_occurrence_order() -> None:
    assert dedupe_sources(["a", "b", "a", "c", "b"]) == ["a", "b", "c"]


def test_hit_at_k_uses_distinct_sources() -> None:
    ranked = ["a", "a", "a", "b"]
    assert hit_at_k(ranked, "b", 1) is False
    assert hit_at_k(ranked, "b", 2) is True


@pytest.mark.parametrize(
    ("ranked", "expected", "rr"),
    [
        (["a", "b", "c"], "a", 1.0),
        (["x", "a", "b"], "a", 0.5),
        (["x", "x", "a", "a", "b"], "b", 1 / 3),
        (["x", "y"], "z", 0.0),
    ],
)
def test_reciprocal_rank(ranked: list[str], expected: str, rr: float) -> None:
    assert reciprocal_rank(ranked, expected) == pytest.approx(rr)


def test_aggregate_matches_hand_computed_values() -> None:
    cases = [
        RetrievalCase(["a", "b"], "a"),  # rank 1
        RetrievalCase(["x", "a"], "a"),  # rank 2
        RetrievalCase(["x", "y"], "z"),  # absent
    ]
    metrics = aggregate(cases, k=2)
    assert metrics["hit@1"] == pytest.approx(1 / 3)
    assert metrics["hit@2"] == pytest.approx(2 / 3)
    assert metrics["mrr"] == pytest.approx(0.5)


def test_aggregate_of_nothing_is_zero() -> None:
    assert aggregate([], k=5) == {"hit@1": 0.0, "hit@5": 0.0, "mrr": 0.0}
