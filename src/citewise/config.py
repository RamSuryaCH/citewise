"""Runtime settings, read from CITEWISE_* environment variables."""

from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_MIN_SCORE = {"ollama": 0.5, "mock": 0.1}


class Settings(BaseSettings):
    """Service configuration. Every field can be overridden with a CITEWISE_ prefixed variable."""

    model_config = SettingsConfigDict(env_prefix="CITEWISE_", env_file=".env", extra="ignore")

    embedder: Literal["ollama", "mock"] = "ollama"
    generator: Literal["ollama", "mock"] = "ollama"
    ollama_url: str = "http://localhost:11434"
    embed_model: str = "nomic-embed-text"
    gen_model: str = "llama3.2:3b"
    chroma_dir: str = "./data/chroma"
    collection: str = "citewise"
    chunk_size: int = Field(default=800, gt=0)
    chunk_overlap: int = Field(default=150, ge=0)
    top_k: int = Field(default=5, ge=1)
    # Cosine-similarity floor below which /query refuses. None picks a per-embedder default
    # calibrated on eval/ (see README): scores from different embedders are not comparable.
    min_score: float | None = Field(default=None, ge=0.0, le=1.0)

    @property
    def effective_min_score(self) -> float:
        """The refusal threshold in use: explicit ``min_score`` or the embedder's default."""
        if self.min_score is not None:
            return self.min_score
        return DEFAULT_MIN_SCORE[self.embedder]

    @model_validator(mode="after")
    def _overlap_below_size(self) -> "Settings":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        return self
