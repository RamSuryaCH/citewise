import pytest
from pydantic import ValidationError

from citewise.config import DEFAULT_MIN_SCORE, Settings


def test_min_score_defaults_per_embedder():
    assert Settings(embedder="ollama").effective_min_score == DEFAULT_MIN_SCORE["ollama"]
    assert Settings(embedder="mock").effective_min_score == DEFAULT_MIN_SCORE["mock"]


def test_explicit_min_score_wins():
    assert Settings(embedder="ollama", min_score=0.7).effective_min_score == 0.7


def test_overlap_must_be_below_size():
    with pytest.raises(ValidationError):
        Settings(chunk_size=100, chunk_overlap=100)
