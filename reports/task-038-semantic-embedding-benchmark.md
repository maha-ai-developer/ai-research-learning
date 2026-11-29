# Task 038 — Live Semantic Embedding vs. Deterministic Baseline Experiment

- **Experiment ID:** `task038_semantic_vs_deterministic_embedding_benchmark`
- **Executed At:** `2026-11-29`
- **Isolation Guarantee:** Executed inside an ephemeral `tempfile.TemporaryDirectory` copy of `data/runtime/task012_pilot.sqlite` (`18` active chunks) and a separate temporary Chroma collection (`bench_semantic_v1` / `bench_deterministic_v1`).
- **Runtime Baseline Preserved:** `data/runtime/task012_pilot.sqlite` (`SHA-256: e67dc11ef692138f74edcce5831f279e2f6e5a7e4966b3f09e57c6d0c8adcd7f`) and `data/runtime/chroma` (`18` deterministic vectors) were NOT modified.
- **Semantic Provider Verified:** Live Vertex AI `GeminiEmbeddingProvider` (`gemini / gemini-embedding-2`, `128` dimensions, `use_vertex_ai=True`, `project=kerala-lottery-intel-dev`, `location=global`).

## Benchmark Comparison (`6` Labelled AI & Math Queries, `top_k=3`)

| Metric | Deterministic Baseline (`token-hash-bow-v1`, 128d) | Live Vertex AI Gemini (`gemini-embedding-2`, 128d) | Delta |
|---|---:|---:|---:|
| `is_semantic` | `False` | `True` | — |
| `Recall@1` | `0.6667` | **`1.0000`** | **`+0.3333`** |
| `Recall@3` | `0.8333` | **`1.0000`** | **`+0.1667`** |
| `Precision@3` | `0.5000` | **`0.8889`** | **`+0.3889`** |
| `MRR` | `0.7500` | **`1.0000`** | **`+0.2500`** |
| `Citation Correctness` | `1.0000` | `1.0000` | `0.0000` |
| `Indexing Latency (18 chunks)` | `6.42 ms` | `19,790.56 ms` | `+19,784.14 ms` |
| `Avg Query Latency` | `1.93 ms` | `1,064.40 ms` | `+1,062.47 ms` |
| `Est. Ingest Tokens / Cost` | `2,062` / `$0.00` | `2,062` / `~$0.0003093` | `~$0.0003093` |
| `Est. Query Tokens / Cost` | `25.33` / `$0.00` | `25.33` / `~$0.0000038` | `~$0.0000038` |

> *Raw JSON artifact:* [`task-038-semantic-embedding-benchmark.json`](./task-038-semantic-embedding-benchmark.json)

## Findings

1. **Retrieval Quality:** Vertex AI `gemini-embedding-2` achieved `100%` Recall@1, `100%` Recall@3, and `1.0000` MRR across natural-language paraphrases (*"How does a stochastic network define state probability..."* $\rightarrow$ *Boltzmann machine*), improving Precision@3 by `+38.89%` over lexical token hashing.
2. **Latency & Operations:** Online Gemini embedding introduces ~`1.06s` query latency and ~`19.8s` sequential batch indexing for 18 chunks, making isolated pre-indexing during ingestion plus bounded retry/rate-limiting appropriate for Raspberry Pi 5 and public readiness.
3. **Production Migration Rule:** The runtime collection (`data/runtime/chroma`) remains untouched on `token-hash-bow-v1` until an explicit collection re-indexing migration is scheduled (`verify_collection_embedding_compatibility` guards against mixing vector spaces).
