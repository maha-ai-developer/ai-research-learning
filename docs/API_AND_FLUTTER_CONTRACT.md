# API-First & Mobile-Ready Architecture (`v1`) — Web & Flutter Contract

## 1. Staged User & Ownership Model

To keep the platform **personal-first** today while remaining **public-ready** without breaking APIs or schemas:

- **Stage 1 (Implemented Now — `STAGE_1_PERSONAL`):**
  - Full single-learner persistent workspace (`default_learner` or named local `learner_id`), plus isolated `learner_profiles`, `learner_goals`, `learner_diagnostic_sessions`, `learner_lesson_progress`, `learner_assessment_attempts`, and `learner_lab_experiments`.
  - Requests supplying `X-Learner-Id` enforce strict resource ownership verification (`assert_learner_ownership` $\rightarrow$ `403 LEARNER_ACCESS_FORBIDDEN` on cross-learner access/mutations).
- **Stage 2 (`STAGE_2_AUTHENTICATED_ACCOUNTS`):**
  - Bind `learner_profiles.auth_provider` + `external_subject_id` to Firebase Authentication JWT `uid` / OIDC claims cleanly without altering learner curriculum or progress foreign keys.
- **Stage 3 (`STAGE_3_MULTI_USER_PUBLIC`):**
  - Enable self-registration, tenant-scoped rate limiting, and cloud PostgreSQL / Firestore persistence.
- **Stage 4 (`STAGE_4_COMMUNITY_COLLABORATION`):**
  - Opt-in curriculum sharing and peer study cohorts, keeping individual progress private by default.

---

## 2. Flutter Mobile Readiness Rules

1. **Zero Business Logic Duplication:** The future Flutter client (iOS/Android) must NOT reimplement prerequisite DAG sorting, citation verification, rubric evaluation, or math lab simulation formulas. Every workflow executes via `/api/v1/*`.
2. **Design System Parity:** Fetch shared Light & Dark tokens directly from `GET /api/v1/system/design-tokens` (`Scholarly Paper` Light: `#FAF8F5` canvas / `#C84B31` terracotta / `#1E6F5C` viridian; `Carbon Studio` Dark: `#121316` canvas / `#F4F3EF` parchment / `#E26D52` coral / `#34A88E` jade).
3. **Machine-Readable Contract:** Inspect `GET /api/v1/openapi.json` for versioned routes and RFC 9457 (`error_code`, `title`, `status`, `detail`, `instance`) error envelopes.

---

## 3. Core `/api/v1/*` Product Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/healthz` | `GET` | Liveness & SQLite knowledge store health |
| `/readyz` | `GET` | Full readiness (knowledge DB, progress DB, Chroma, 5-role providers) |
| `/api/v1/openapi.json` | `GET` | OpenAPI 3.1 contract specification |
| `/api/v1/system/providers` | `GET` | Safe 5-role provider readiness (no secrets) |
| `/api/v1/system/design-tokens` | `GET` | Shared Web & Flutter theme tokens |
| `/api/v1/learners/{learner_id}/profile` | `GET`, `PUT` | Learner profile, existing knowledge & theme preference |
| `/api/v1/learners/{learner_id}/dashboard` | `GET` | Home dashboard telemetry (goal, progress, diagnostic, next action) |
| `/api/v1/learners/{learner_id}/goals` | `GET`, `POST` | Create/list goals & trigger prerequisite-validated curriculum |
| `/api/v1/diagnostics/start` | `POST` | Initialize 7-domain prerequisite diagnostic session |
| `/api/v1/diagnostics/{diagnostic_id}/submit` | `POST` | Score diagnostic answers & persist knowledge gaps |
| `/api/v1/curricula/{cid}/lessons/{lid}` | `GET` | Lesson Studio detail, citations & multi-perspective math |
| `/api/v1/curricula/{cid}/lessons/{lid}/teach` | `POST` | Teaching Agent at chosen explanation depth (5 levels) |
| `/api/v1/curricula/{cid}/lessons/{lid}/assess` | `POST` | Assessment Agent evaluation & mastery boundary check |
| `/api/v1/curricula/{cid}/progress` | `GET` | Persistent learner progress & knowledge gaps |
| `/api/v1/curricula/{cid}/recommendations` | `GET` | Evidence-grounded next lesson recommendation |
| `/api/v1/search/semantic` | `POST` | Hybrid vector chunk search with provenance & license metadata |
| `/api/v1/lab/presets` | `GET` | List safe interactive math/neural lab presets |
| `/api/v1/lab/run` | `POST` | Execute bounded pure-Python simulation & record history |
| `/api/v1/lab/history` | `GET` | Retrieve persisted lab experiments |
