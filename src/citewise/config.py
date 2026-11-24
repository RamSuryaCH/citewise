"""Runtime settings, read from CITEWISE_* environment variables."""

from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Service configuration. Every field can be overridden with a CITEWISE_ prefixed variable."""

    model_config = SettingsConfigDict(env_prefix="CITEWISE_", extra="ignore")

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
    min_score: float = Field(default=0.35, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _overlap_below_size(self) -> "Settings":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        return self
