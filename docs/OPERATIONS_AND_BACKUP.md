# Operations, Provider Configuration, Security & Backup Guide (Task 038)

## 1. Local Development & Raspberry Pi 5 Operation

- The platform runs as a lightweight local-first Python monolith (`ThreadingHTTPServer` bound to `127.0.0.1` by default) designed to run comfortably on Raspberry Pi 5 without heavy sandbox containers.
- Start the API and unified Web application:
  ```bash
  PYTHONPATH=src:. .venv/bin/python -m ai_research_learning.api \
    --db data/runtime/task012_pilot.sqlite \
    --progress-db data/runtime/learning_progress.sqlite \
    --chroma-dir data/runtime/chroma \
    --host 127.0.0.1 --port 8000
  ```
- Open `http://127.0.0.1:8000/` in a desktop or mobile browser.

---

## 2. Independent 5-Role Runtime AI Provider Configuration

Configure each role independently via environment variables or `.env` (never commit secrets or expose them in API responses/UI/logs):

| Role | Env Var | Offline Default | Live Gemini Runtime Option |
|---|---|---|---|
| **Embeddings** | `AI_LEARNING_EMBEDDING_PROVIDER` | `local_deterministic` (`token-hash-bow-v1`, 128d) | `gemini` (`gemini-embedding-2`) |
| **Text Generation** | `AI_LEARNING_GENERATION_PROVIDER` | `retrieval_only` | `gemini` (`gemini-3.8-flash`) |
| **Structured Extraction** | `AI_LEARNING_EXTRACTION_PROVIDER` | `deterministic_heuristic` | `gemini` (`gemini-3.8-flash`) |
| **Assessment Critique** | `AI_LEARNING_ASSESSMENT_PROVIDER` | `deterministic_rubric` | `gemini` (`gemini-3.8-flash`) |
| **Reranking** | `AI_LEARNING_RERANK_PROVIDER` | `deterministic_lexical` | Deterministic cosine+lexical blend |

Vertex AI ADC configuration (verified in this workspace):
- `AI_LEARNING_GEMINI_USE_VERTEX_AI=true`
- `AI_LEARNING_VERTEX_PROJECT=kerala-lottery-intel-dev`
- `AI_LEARNING_VERTEX_LOCATION=global`

Controls implemented in `rag.py` and `providers.py`:
- Request timeout (`30s`), bounded context truncation (`12,000` chars), bounded HTTP 429 exponential backoff with jitter (`DEFAULT_HTTP_MAX_RETRIES=3`), `Retry-After` parsing, secret redaction (`redact_secrets`), and per-learner token-bucket rate limiting (`TokenBucketRateLimiter`).
- Live AI output is explicitly labeled `GENERATED_INTERPRETATION` and kept separate from verified `CURRICULUM_READY_EVIDENCE` citations.

---

## 3. Storage Boundaries, Backup & Recovery

- **Read-Only Knowledge Store (`data/runtime/task012_pilot.sqlite`)** and **Chroma Index (`data/runtime/chroma`)**: Preserved immutable during normal web/learner interactions (`mode=ro`, `PRAGMA query_only = ON`). Do NOT mutate or overwrite without running the verified index migration & consistency checks (`verify_index_consistency`).
- **Learner State Database (`data/runtime/learning_progress.sqlite`)**: Stores forward-only schema migrations for `LearningProgressStore` (`v1–v2`) and `ProductStateStore` (`v1–v2` in `product_schema_migrations`).
- **Creating Verified Backups:**
  ```python
  from ai_research_learning.learning_experience import create_sqlite_backup
  report = create_sqlite_backup(
      "data/runtime/learning_progress.sqlite",
      "data/backups/learning_progress_backup.sqlite",
  )
  # Uses sqlite3.Connection.backup() + PRAGMA integrity_check + SHA-256 verification
  ```
- **Recovery:** Stop the API server, copy the verified backup file (`integrity_check == "ok"`) back to `data/runtime/learning_progress.sqlite`, start the server, and confirm `GET /readyz` reports `"ready": true`.

---

## 4. Security & Reliability Controls

- **Ownership Isolation:** Supplying `X-Learner-Id` restricts access and mutations on profiles, goals, diagnostics, progress, and lab history to that learner (`403 LEARNER_ACCESS_FORBIDDEN`).
- **No Untrusted Code Execution:** Learning Lab simulations run strictly via bounded, parameterized pure-Python math routines (`LearningLabService`).
- **RFC 9457 Error Envelopes:** Validation errors, auth rejections (`403`), rate limits (`429`), and missing records (`404`) return deterministic structured JSON without stack traces or credentials.
