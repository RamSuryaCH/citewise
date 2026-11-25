# citewise

**Local-first RAG with citations you can check: every answer points to the file, page or character offsets, and score it came from, and it refuses when nothing relevant is indexed.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-009688.svg)
![Chroma](https://img.shields.io/badge/Chroma-vector%20store-FF6F61.svg)
![Ollama](https://img.shields.io/badge/Ollama-local%20models-000000.svg)
![Swift 5.9+](https://img.shields.io/badge/Swift-5.9%2B%20SwiftUI%20client-F05138.svg)

![citewise demo: ingest and a cited query with Ollama](docs/demo.gif)

*Real recording, not mocked: Ollama `nomic-embed-text` + `llama3.2:3b` on the sample corpus; the second question is refused. Script: [docs/demo.sh](docs/demo.sh).*

## At a glance

- **What it does:** indexes Markdown, text and PDF files, then answers questions with `[n]` citations. Each citation gives the source file, the PDF page or character offsets, the similarity score and a snippet. If nothing scores above the threshold, it refuses without calling the LLM.
- **Stack:** Python 3.12, FastAPI, Chroma (embedded vector store, cosine), Ollama for embeddings and generation, pypdf.
- **Eval:** Ollama `nomic-embed-text`: hit@1 1.00, MRR 1.00 on 27 questions; 6/6 off-topic questions refused. The corpus is small and self-written.
- **Tests:** 65 pytest tests; `ruff` check and format are clean.
- **Apple client:** SwiftUI macOS/iOS app in `apple/`. Not yet tested on a Mac. The core library is unit-tested on Linux (24 Swift tests).
- **Fully local:** runs on a laptop with no API keys and no paid APIs.

## Architecture

```mermaid
flowchart LR
    subgraph Ingest
        F[".md / .txt / .pdf"] --> L["loaders<br/>(pypdf per page)"]
        L --> C["chunker<br/>800-char windows, 150 overlap"]
        C --> E1["embedder<br/>Ollama nomic-embed-text | mock"]
        E1 --> S[("Chroma<br/>persistent, cosine")]
    end
    subgraph Query
        Q["POST /query"] --> E2["embed question"]
        E2 --> S
        S --> R["top-k hits + scores"]
        R --> T{"best score >= min_score?"}
        T -- no --> X["refusal, no LLM call"]
        T -- yes --> G["generator<br/>Ollama llama3.2:3b | mock"]
        G --> A["answer with [n] markers<br/>+ citations"]
    end
```

| Module | Role |
| --- | --- |
| `loaders.py` | Reads `.md`/`.markdown`/`.txt` as one segment, PDFs as one segment per page. |
| `chunking.py` | Character windows with overlap; cuts prefer paragraph, sentence, then word breaks; offsets map exactly back to the source text. |
| `embeddings.py` | `OllamaEmbedder` (`/api/embed`) and `MockEmbedder` (hashed bag of words + bigrams, L2-normalised). |
| `store.py` | Thin wrapper over a Chroma collection using cosine distance; score = 1 - distance. |
| `ingest.py` | Content-hash document ids; re-ingesting the same file replaces its chunks. |
| `rag.py` | Retrieval, score threshold, generation, numbered citations. |
| `generation.py` | `OllamaGenerator` (`/api/chat`, answer only from context, cite `[n]`) and an extractive `MockGenerator`. |
| `api.py` / `cli.py` | FastAPI app and a `citewise` CLI (`ingest`, `query`, `serve`). |
| `eval/run_eval.py` | Retrieval metrics (hit@1, hit@k, MRR) and refusal-threshold checks. |

## Quickstart (macOS)

Requires Python 3.12 (`brew install python@3.12`). `make install` uses `python3.12`; override with `make install PY=/path/to/python`.

```bash
git clone https://github.com/RamSuryaCH/citewise.git
cd citewise
make install            # creates .venv and installs citewise with dev tools
```

### Mock path (no model needed)

```bash
export CITEWISE_EMBEDDER=mock CITEWISE_GENERATOR=mock
.venv/bin/citewise ingest eval/corpus
.venv/bin/citewise query "What is the weakness of a fixed window counter?"
```

For the API, run `make run-mock` (http://127.0.0.1:8000, docs at `/docs`). The mock matches
words, not meaning, so its eval numbers are lower (see [Evaluation](#evaluation)).

### Ollama path (real local models)

```bash
brew install ollama     # or download the app from ollama.com
ollama serve            # skip if the Ollama app is already running
ollama pull nomic-embed-text
ollama pull llama3.2:3b

.venv/bin/citewise ingest eval/corpus      # or your own folder of .md/.txt/.pdf
make run                                    # API on http://127.0.0.1:8000
```

Settings come from `CITEWISE_*` environment variables or a `.env` file; see
[`.env.example`](.env.example). The vector store lives in `./data/chroma` (git-ignored).

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Status, active embedder and generator, chunk count. |
| `POST` | `/documents` | Multipart upload of one `.md`/`.markdown`/`.txt`/`.pdf` file. |
| `GET` | `/documents` | Indexed documents with chunk counts. |
| `DELETE` | `/documents/{doc_id}` | Remove a document's chunks (404 if unknown). |
| `POST` | `/query` | `{"question": "...", "k": 5}` → answer, citations, `refused`. |

Unsupported or empty uploads return 400. If Ollama is unreachable the API returns 502 with a
hint instead of a stack trace.

```bash
curl -F file=@eval/corpus/rate-limiting.md http://127.0.0.1:8000/documents
# {"doc_id":"50e3fdf47161ed77","source":"rate-limiting.md","chunks":3}

curl -s http://127.0.0.1:8000/query -H 'content-type: application/json' \
  -d '{"question": "How do I keep database files when a container is deleted?", "k": 3}'
```

A real response from this repo's sample corpus, using Ollama `nomic-embed-text` and
`llama3.2:3b` (third citation trimmed):

```json
{
  "answer": "To keep database files when a container is deleted, use volumes [1].",
  "citations": [
    {
      "id": 1,
      "chunk_id": "9a2940b1eaeb2aee:1",
      "doc_id": "9a2940b1eaeb2aee",
      "source": "eval/corpus/containers.pdf",
      "page": 2,
      "start": 0,
      "end": 655,
      "score": 0.7048,
      "snippet": "Data and networking Anything written inside a container's writable layer is lost when the container is removed. Volumes are the recommended way to persist data such as database files; they are managed by the container engine and survive..."
    },
    {
      "id": 2,
      "chunk_id": "9a2940b1eaeb2aee:0",
      "doc_id": "9a2940b1eaeb2aee",
      "source": "eval/corpus/containers.pdf",
      "page": 1,
      "start": 0,
      "end": 654,
      "score": 0.557,
      "snippet": "Containers and images A container image is a read-only template made of stacked filesystem layers. ..."
    }
  ],
  "refused": false
}
```

An off-topic question is refused without calling the LLM:

```bash
curl -s http://127.0.0.1:8000/query -H 'content-type: application/json' \
  -d '{"question": "Who won the 2011 Cricket World Cup final?"}'
# {"answer":"I couldn't find relevant context in the indexed documents to answer that.","citations":[],"refused":true}
```

## Evaluation

`eval/` holds a small corpus I wrote for this project (8 short technical notes in Markdown/text,
plus a 2-page PDF), 27 questions labelled with the document that answers them, and 6 off-topic
questions. Questions are mostly paraphrased rather than copied from the text. Retrieval is scored
at the document level: hit@1, hit@3 (expected document among the top 3 distinct documents) and
mean reciprocal rank.

```bash
make eval            # mock embedder
make eval-ollama     # Ollama nomic-embed-text
```

Results from 24 Nov 2026 (9 documents, 22 chunks, 27 questions, default chunking):

| Embedder | hit@1 | hit@3 | MRR | In-scope answered | Off-topic refused | Threshold |
| --- | --- | --- | --- | --- | --- | --- |
| Ollama `nomic-embed-text` (v1.5, Q8_0 GGUF) | 1.000 | 1.000 | 1.000 | 27/27 | 6/6 | 0.50 |
| Mock (hashed bag of words) | 0.889 | 0.963 | 0.918 | 27/27 | 1/6 | 0.10 |

How to read these honestly:

- The corpus is small and its topics are far apart, so perfect retrieval with a real embedding
  model is expected here; it is a regression check, not a benchmark.
- The Ollama run varies slightly between runs on CPU. Across reruns on 24 Nov 2026, the lowest
  in-scope top score was 0.513–0.515 and the highest off-topic top score was 0.490–0.492. The
  0.50 threshold sits in that thin gap. It was picked by looking at this same set, so expect to
  recalibrate on your own documents.
- The mock embedder cannot tell off-topic from in-scope questions reliably (in-scope top scores
  range from 0.15 to 0.46, off-topic ones reach 0.23); its threshold only exists so the demo answers.

## Apple client

A SwiftUI app in [`apple/CitewiseClient`](apple/CitewiseClient) that asks `/query` on a configurable
base URL. `[n]` markers in the answer are tappable links to a citation list showing source, page or
offsets, score and snippet. It has loading, error with retry, and refusal states.

**Status: Not yet tested on a Mac.** The core library (`CitewiseCore`) is unit-tested on Linux.
Details and run steps: [apple/CitewiseClient/README.md](apple/CitewiseClient/README.md).

On-device embeddings are a roadmap item. The repo has only a protocol stub.

## Design decisions

- **Chunking.** 800-character windows with 150 characters of overlap. Cuts prefer a paragraph
  break, then a sentence end, then whitespace, in the second half of the window, and overlapping
  chunks start on a word boundary. Characters rather than tokens keep the chunker
  model-independent and make offsets exact: `text[start:end] == chunk.text`, which is what makes
  citations checkable. PDFs are chunked per page, so a chunk never spans pages and always has a
  page number; for PDFs, offsets are relative to that page's extracted text.
- **Chroma over pgvector.** Chroma runs embedded in the Python process with a persistent
  directory: no Docker, no database server, nothing to keep running on a MacBook. The store is
  behind a small `VectorStore` class, so swapping in pgvector later touches one module.
  Embeddings are computed by citewise, not by Chroma, so the same embedder serves ingestion,
  queries and the eval.
- **Refusal threshold.** If no retrieved chunk scores at least `min_score` (cosine similarity),
  the service refuses and never calls the generator, so the LLM cannot answer from its own
  memory. Scores from different embedders are not comparable, so the default is per embedder
  (Ollama 0.50, mock 0.10) and can be overridden with `CITEWISE_MIN_SCORE`.
- **Content-hash ids.** A document id is the first 16 hex characters of the SHA-256 of its bytes,
  and chunk ids are `<doc_id>:<index>`. Re-ingesting the same file replaces its chunks instead of
  duplicating them; new chunks are embedded before old ones are deleted.
- **Mock providers.** Tests inject a deterministic embedder and generator through
  `create_app(...)`, so the suite is fast, offline and does not depend on model behaviour.

## Honest limits

- **Apple client not yet built or run on a Mac.** Only `CitewiseCore` has been built and tested,
  on Linux. The SwiftUI views have not been type-checked.
- **On-device embeddings are not implemented.** Only a protocol stub exists.
- **The refusal threshold was tuned on the same small eval set** it is reported on. Recalibrate
  on your own documents.
- **No Docker setup is provided.** Setup is the local Python and Ollama steps above.
- Citations list every chunk that passed the threshold. The generator may not reference all of
  them, and a 3B model sometimes places `[n]` markers loosely. Checking that each marker is
  supported by its passage is not implemented yet.
- Dense retrieval only. Hybrid BM25 + vector search with reciprocal rank fusion, and a
  re-ranker, are the next steps.
- No authentication, rate limiting or multi-tenancy; this is a local tool, not a hosted service.
- PDF support is text extraction with pypdf: no OCR for scanned PDFs, no table structure.
- The eval set is small and self-written; a larger, harder set with near-duplicate documents
  would be more informative.
- Answers are not streamed.

## Tests

```bash
make test    # pytest, all with mock providers and in-memory Chroma
make lint    # ruff check + ruff format --check
cd apple/CitewiseClient && swift test   # 24 XCTest cases for CitewiseCore
```

The pytest suite covers chunking (offsets, overlap, boundaries), loaders (Markdown, text, PDF,
rejected types), the mock embedder, retrieval ordering, delete and re-ingest in Chroma, citation
numbering and the refusal path (the generator is never called), every API endpoint, the metric
maths, and a smoke run of the eval script.

## Author

Ram Surya Chelluboyina ([@RamSuryaCH](https://github.com/RamSuryaCH)). MIT licensed; see
[LICENSE](LICENSE).

The sample corpus in `eval/corpus/` was written for this project and is covered by the same
license.

## Off Campus

Built for GrowthX x AWS Developers Off Campus. Off Campus code: `PXKN2X`.
