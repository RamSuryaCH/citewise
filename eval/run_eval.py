"""Retrieval evaluation for citewise.

Indexes ``eval/corpus`` into a throwaway in-memory Chroma collection with the configured
embedder, runs every question in ``eval/questions.jsonl`` and reports hit@1, hit@k and MRR at
the document level. It also reports how the refusal threshold behaves on in-scope questions and
on the off-topic questions in ``eval/out_of_scope.jsonl``.

Usage:
    python eval/run_eval.py --embedder mock
    python eval/run_eval.py --embedder ollama --min-score 0.5
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import uuid
from pathlib import Path

from citewise.config import Settings
from citewise.embeddings import get_embedder
from citewise.evaluation import RetrievalCase, aggregate
from citewise.ingest import ingest_bytes
from citewise.store import VectorStore

EVAL_DIR = Path(__file__).resolve().parent
CORPUS_DIR = EVAL_DIR / "corpus"


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--embedder", choices=["mock", "ollama"], default=None)
    parser.add_argument("--k", type=int, default=3, help="cutoff for hit@k (distinct documents)")
    parser.add_argument("--min-score", type=float, default=None, help="refusal threshold")
    parser.add_argument("--json", type=Path, default=None, help="also write results to this file")
    args = parser.parse_args(argv)

    overrides = {"embedder": args.embedder} if args.embedder else {}
    if args.min_score is not None:
        overrides["min_score"] = args.min_score
    settings = Settings(**overrides)
    embedder = get_embedder(settings)
    store = VectorStore(path=None, collection=f"eval-{uuid.uuid4().hex[:8]}")

    files = sorted(p for p in CORPUS_DIR.iterdir() if p.is_file())
    total_chunks = sum(
        ingest_bytes(p.name, p.read_bytes(), embedder, store, settings).chunks for p in files
    )

    questions = _read_jsonl(EVAL_DIR / "questions.jsonl")
    off_topic = _read_jsonl(EVAL_DIR / "out_of_scope.jsonl")

    cases: list[RetrievalCase] = []
    top_scores: list[float] = []
    misses: list[str] = []
    # Fetch extra chunks so that k distinct documents are usually available after dedupe.
    fetch = max(args.k * 4, 10)
    for item in questions:
        hits = store.query(embedder.embed_query(item["question"]), fetch)
        ranked = [h.source for h in hits]
        cases.append(RetrievalCase(ranked_sources=ranked, expected=item["expected_source"]))
        top_scores.append(hits[0].score if hits else 0.0)
        if not ranked or ranked[0] != item["expected_source"]:
            misses.append(f"  - {item['question']!r}: top={ranked[0] if ranked else None}")

    off_scores = []
    for item in off_topic:
        hits = store.query(embedder.embed_query(item["question"]), 1)
        off_scores.append(hits[0].score if hits else 0.0)

    metrics = aggregate(cases, k=args.k)
    answered = sum(s >= settings.effective_min_score for s in top_scores)
    refused_off = sum(s < settings.effective_min_score for s in off_scores)
    model = settings.embed_model if settings.embedder == "ollama" else "hashed bag-of-words"
    report = {
        "embedder": settings.embedder,
        "embed_model": model,
        "documents": len(files),
        "chunks": total_chunks,
        "questions": len(questions),
        **{key: round(value, 3) for key, value in metrics.items()},
        "min_score": settings.effective_min_score,
        "in_scope_answered": f"{answered}/{len(questions)}",
        "off_topic_refused": f"{refused_off}/{len(off_topic)}",
        "in_scope_top_score_min": round(min(top_scores), 3),
        "in_scope_top_score_median": round(statistics.median(top_scores), 3),
        "off_topic_top_score_max": round(max(off_scores), 3) if off_scores else None,
    }

    print(f"citewise retrieval eval  (embedder={settings.embedder}, model={model})")
    for key, value in report.items():
        print(f"  {key:28} {value}")
    if misses:
        print("hit@1 misses:")
        print("\n".join(misses))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2) + "\n", "utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
