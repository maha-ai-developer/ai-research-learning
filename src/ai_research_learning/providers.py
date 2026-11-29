"""Runtime AI Provider Abstraction, Rate Limiting, and Semantic Benchmark (Task 038).

Supports five independently configurable provider roles without coupling the
product to a single model or leaking credentials:
1. Text generation (`GenerationProvider` via `rag.py`)
2. Embeddings (`EmbeddingProvider` via `rag.py`)
3. Structured extraction (`StructuredExtractionProvider`)
4. Assessment advisory reasoning (`AssessmentReasoningProvider`)
5. Optional reranking (`RerankingProvider`)

Preserves deterministic offline fallback and keeps `data/runtime/task012_pilot.sqlite`
and `data/runtime/chroma` completely untouched during semantic benchmarking.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import threading
import time
from typing import Any, Callable, Mapping, Protocol, Sequence

from knowledge_store import KnowledgeStore

from .rag import (
    DEFAULT_CHROMA_DIR,
    DEFAULT_DOTENV_PATH,
    DEFAULT_HTTP_MAX_RETRIES,
    DEFAULT_RUNTIME_DB_PATH,
    DEFAULT_VERTEX_LOCATION,
    DEFAULT_VERTEX_PROJECT,
    ChromaPersistentVectorStore,
    DeterministicHashEmbeddingProvider,
    EmbeddingProvider,
    GeminiEmbeddingProvider,
    GeminiGenerationProvider,
    GenerationProvider,
    HttpPostJsonFn,
    LocalRAGPipeline,
    ProviderConfig,
    ProviderNotConfiguredError,
    ProviderRateLimitError,
    RAGPromptInput,
    RetrievedChunk,
    RetrievalOnlyFallbackGenerationProvider,
    _default_http_post_json,
    build_vertex_ai_model_endpoint,
    create_embedding_provider,
    create_generation_provider,
    get_vertex_adc_access_token,
    load_dotenv_file,
    redact_secrets,
)


DEFAULT_MAX_CONTEXT_CHARS = 12_000
DEFAULT_REQUEST_TIMEOUT_SECONDS = 30.0
DEFAULT_RATE_LIMIT_CAPACITY = 30.0
DEFAULT_RATE_LIMIT_REFILL_PER_SECOND = 0.5  # 30 req/min sustained per learner


def enforce_context_limit(text: str, *, max_chars: int = DEFAULT_MAX_CONTEXT_CHARS) -> tuple[str, bool]:
    """Deterministically bound prompt/document context length before provider calls."""
    cleaned = str(text or "")
    limit = max(256, int(max_chars))
    if len(cleaned) <= limit:
        return cleaned, False
    truncated = cleaned[: limit - 24].rstrip() + "\n...[CONTEXT_TRUNCATED]"
    return truncated, True


def estimate_token_count(text: str) -> int:
    """Estimate token count conservatively (~4 chars/token) for quota and cost reporting."""
    cleaned = str(text or "").strip()
    if not cleaned:
        return 0
    return max(1, (len(cleaned) + 3) // 4)


# ---------------------------------------------------------------------------
# Role 3: Structured Extraction Providers
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class StructuredExtractionResult:
    """Normalized key-concept extraction output with provider provenance."""

    provider_name: str
    model_name: str
    mode: str  # "DETERMINISTIC_OFFLINE" | "GEMINI_STRUCTURED"
    key_concepts: tuple[str, ...]
    definitions: tuple[str, ...]
    equations: tuple[str, ...]
    summary_note: str
    truncated_input: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider_name": self.provider_name,
            "model_name": self.model_name,
            "mode": self.mode,
            "key_concepts": list(self.key_concepts),
            "definitions": list(self.definitions),
            "equations": list(self.equations),
            "summary_note": self.summary_note,
            "truncated_input": self.truncated_input,
        }


class StructuredExtractionProvider(Protocol):
    """Protocol for structured mathematical/conceptual extraction."""

    @property
    def provider_name(self) -> str: ...

    @property
    def model_name(self) -> str: ...

    def is_configured(self) -> bool: ...

    def extract_structure(self, title: str, text: str) -> StructuredExtractionResult: ...


class DeterministicStructuredExtractionProvider:
    """Offline heuristic extractor used when external extraction LLM is unconfigured or disabled."""

    @property
    def provider_name(self) -> str:
        return "deterministic_heuristic"

    @property
    def model_name(self) -> str:
        return "regex-structural-v1"

    def is_configured(self) -> bool:
        return True

    def extract_structure(self, title: str, text: str) -> StructuredExtractionResult:
        bounded, was_truncated = enforce_context_limit(text)
        lines = [ln.strip() for ln in bounded.splitlines() if ln.strip()]
        equations = tuple(
            ln for ln in lines if ("=" in ln or "$$" in ln) and len(ln) <= 180
        )[:6]
        defs = tuple(
            ln for ln in lines if any(k in ln.lower() for k in (" is a ", " defined as ", " refers to "))
        )[:5]
        concept_tokens: list[str] = []
        for kw in (
            "vector",
            "matrix",
            "gradient",
            "chain rule",
            "backpropagation",
            "activation",
            "sigmoid",
            "softmax",
            "loss",
            "attention",
            "transformer",
            "regularization",
        ):
            if kw in bounded.lower() and kw not in concept_tokens:
                concept_tokens.append(kw)
        return StructuredExtractionResult(
            provider_name=self.provider_name,
            model_name=self.model_name,
            mode="DETERMINISTIC_OFFLINE",
            key_concepts=tuple(concept_tokens[:8]),
            definitions=defs,
            equations=equations,
            summary_note=f"Deterministic offline structural extraction for '{title}' ({len(lines)} non-empty lines).",
            truncated_input=was_truncated,
        )


class GeminiStructuredExtractionProvider:
    """Gemini-backed structured JSON extraction supporting Vertex AI ADC and Developer API."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model_name: str = "gemini-3.8-flash",
        vertex_project: str | None = DEFAULT_VERTEX_PROJECT,
        vertex_location: str = DEFAULT_VERTEX_LOCATION,
        use_vertex_ai: bool = True,
        adc_token_provider: Callable[[], str] | None = None,
        http_post_json: HttpPostJsonFn | None = None,
        max_context_chars: int = DEFAULT_MAX_CONTEXT_CHARS,
    ) -> None:
        self._gen = GeminiGenerationProvider(
            api_key=api_key,
            model_name=model_name,
            vertex_project=vertex_project,
            vertex_location=vertex_location,
            use_vertex_ai=use_vertex_ai,
            adc_token_provider=adc_token_provider,
            http_post_json=http_post_json,
        )
        self._max_context_chars = max_context_chars
        self._fallback = DeterministicStructuredExtractionProvider()

    @property
    def provider_name(self) -> str:
        return "gemini"

    @property
    def model_name(self) -> str:
        return self._gen.model_name

    def is_configured(self) -> bool:
        return self._gen.is_configured()

    def extract_structure(self, title: str, text: str) -> StructuredExtractionResult:
        if not self.is_configured():
            raise ProviderNotConfiguredError("GeminiStructuredExtractionProvider is not configured.")
        bounded, was_truncated = enforce_context_limit(text, max_chars=self._max_context_chars)
        prompt = (
            f"Extract structured learning concepts, definitions, and equations from the following text titled '{title}'.\n"
            "Respond ONLY with valid JSON containing keys: key_concepts (list[str]), definitions (list[str]), "
            "equations (list[str]), summary_note (str).\n\n"
            f"TEXT:\n{bounded}"
        )
        clean_model = self.model_name[len("models/") :] if self.model_name.startswith("models/") else self.model_name
        if self._gen.use_vertex_ai:
            token = self._gen._require_vertex_token()
            assert self._gen.vertex_project is not None
            url = build_vertex_ai_model_endpoint(
                project_id=self._gen.vertex_project,
                location=self._gen.vertex_location,
                model_name=clean_model,
                method="generateContent",
            )
            headers = {
                "Authorization": f"Bearer {token}",
                "x-goog-user-project": self._gen.vertex_project,
                "Content-Type": "application/json",
            }
        else:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{clean_model}:generateContent"
            headers = {
                "x-goog-api-key": str(self._gen._api_key or ""),
                "Content-Type": "application/json",
            }
        payload: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }
        data = self._gen._http_post(url, headers, payload)
        parts = (data.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
        raw_json = "\n".join(
            str(p.get("text", "")) for p in parts if isinstance(p, dict) and not p.get("thought")
        ).strip()
        try:
            parsed = json.loads(raw_json)
            if not isinstance(parsed, dict):
                raise ValueError("Expected JSON object")
        except Exception:
            fb = self._fallback.extract_structure(title, bounded)
            return StructuredExtractionResult(
                provider_name=self.provider_name,
                model_name=self.model_name,
                mode="GEMINI_STRUCTURED_FALLBACK_PARSE",
                key_concepts=fb.key_concepts,
                definitions=fb.definitions,
                equations=fb.equations,
                summary_note=raw_json[:300] or fb.summary_note,
                truncated_input=was_truncated,
            )
        return StructuredExtractionResult(
            provider_name=self.provider_name,
            model_name=self.model_name,
            mode="GEMINI_STRUCTURED",
            key_concepts=tuple(str(x) for x in parsed.get("key_concepts", [])[:10]),
            definitions=tuple(str(x) for x in parsed.get("definitions", [])[:6]),
            equations=tuple(str(x) for x in parsed.get("equations", [])[:6]),
            summary_note=str(parsed.get("summary_note") or f"Structured extraction for {title}"),
            truncated_input=was_truncated,
        )


# ---------------------------------------------------------------------------
# Role 4: Assessment Advisory Reasoning Providers
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class AssessmentReasoningCritique:
    """Advisory reasoning feedback kept separate from deterministic rubric grading."""

    provider_name: str
    model_name: str
    mode: str  # "DETERMINISTIC_RUBRIC_ONLY" | "GEMINI_ADVISORY_CRITIQUE"
    advisory_feedback: str
    reasoning_strengths: tuple[str, ...]
    next_practice_hint: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider_name": self.provider_name,
            "model_name": self.model_name,
            "mode": self.mode,
            "advisory_feedback": self.advisory_feedback,
            "reasoning_strengths": list(self.reasoning_strengths),
            "next_practice_hint": self.next_practice_hint,
        }


class AssessmentReasoningProvider(Protocol):
    """Protocol for optional advisory assessment reasoning critique."""

    @property
    def provider_name(self) -> str: ...

    @property
    def model_name(self) -> str: ...

    def is_configured(self) -> bool: ...

    def critique_reasoning(
        self,
        *,
        exercise_title: str,
        prompt: str,
        submitted_answer: str,
        deterministic_score: float,
        missing_concepts: Sequence[str],
    ) -> AssessmentReasoningCritique: ...


class DeterministicAssessmentReasoningProvider:
    """Offline fallback reasoning provider paired with deterministic rubrics."""

    @property
    def provider_name(self) -> str:
        return "deterministic_rubric"

    @property
    def model_name(self) -> str:
        return "rubric-evaluator-v1"

    def is_configured(self) -> bool:
        return True

    def critique_reasoning(
        self,
        *,
        exercise_title: str,
        prompt: str,
        submitted_answer: str,
        deterministic_score: float,
        missing_concepts: Sequence[str],
    ) -> AssessmentReasoningCritique:
        if deterministic_score >= 0.75 and not missing_concepts:
            hint = "Proceed to the remaining exercise categories in this lesson to verify transferable mastery."
            strengths = ("Addresses core rubric concepts with coherent technical terminology.",)
        elif missing_concepts:
            hint = f"Strengthen your derivation or conceptual explanation by explicitly connecting: {', '.join(missing_concepts[:3])}."
            strengths = ("Demonstrates partial recall of lesson vocabulary.",)
        else:
            hint = "Revisit the Mathematical Perspectives tab and test an example in the Learning Lab before re-submitting."
            strengths = ("Attempt recorded for iterative remediation.",)
        return AssessmentReasoningCritique(
            provider_name=self.provider_name,
            model_name=self.model_name,
            mode="DETERMINISTIC_RUBRIC_ONLY",
            advisory_feedback=(
                f"Deterministic rubric analysis for '{exercise_title}' recorded score={deterministic_score:.2f}. {hint}"
            ),
            reasoning_strengths=strengths,
            next_practice_hint=hint,
        )


class GeminiAssessmentReasoningProvider:
    """Gemini-assisted pedagogical feedback layered alongside deterministic grading."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model_name: str = "gemini-3.8-flash",
        vertex_project: str | None = DEFAULT_VERTEX_PROJECT,
        vertex_location: str = DEFAULT_VERTEX_LOCATION,
        use_vertex_ai: bool = True,
        adc_token_provider: Callable[[], str] | None = None,
        http_post_json: HttpPostJsonFn | None = None,
    ) -> None:
        self._gen = GeminiGenerationProvider(
            api_key=api_key,
            model_name=model_name,
            vertex_project=vertex_project,
            vertex_location=vertex_location,
            use_vertex_ai=use_vertex_ai,
            adc_token_provider=adc_token_provider,
            http_post_json=http_post_json,
        )

    @property
    def provider_name(self) -> str:
        return "gemini"

    @property
    def model_name(self) -> str:
        return self._gen.model_name

    def is_configured(self) -> bool:
        return self._gen.is_configured()

    def critique_reasoning(
        self,
        *,
        exercise_title: str,
        prompt: str,
        submitted_answer: str,
        deterministic_score: float,
        missing_concepts: Sequence[str],
    ) -> AssessmentReasoningCritique:
        if not self.is_configured():
            raise ProviderNotConfiguredError("GeminiAssessmentReasoningProvider is not configured.")
        bounded_ans, _ = enforce_context_limit(submitted_answer, max_chars=2500)
        clean_model = self.model_name[len("models/") :] if self.model_name.startswith("models/") else self.model_name
        user_msg = (
            f"Exercise: {exercise_title}\nPrompt: {prompt}\nLearner Answer: {bounded_ans}\n"
            f"Deterministic Rubric Score: {deterministic_score:.2f}\nMissing concepts: {', '.join(missing_concepts)}\n"
            "Provide concise formative reasoning feedback in JSON with keys: advisory_feedback (str), "
            "reasoning_strengths (list[str]), next_practice_hint (str)."
        )
        if self._gen.use_vertex_ai:
            token = self._gen._require_vertex_token()
            assert self._gen.vertex_project is not None
            url = build_vertex_ai_model_endpoint(
                project_id=self._gen.vertex_project,
                location=self._gen.vertex_location,
                model_name=clean_model,
                method="generateContent",
            )
            headers = {
                "Authorization": f"Bearer {token}",
                "x-goog-user-project": self._gen.vertex_project,
                "Content-Type": "application/json",
            }
        else:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{clean_model}:generateContent"
            headers = {
                "x-goog-api-key": str(self._gen._api_key or ""),
                "Content-Type": "application/json",
            }
        payload = {
            "contents": [{"role": "user", "parts": [{"text": user_msg}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }
        data = self._gen._http_post(url, headers, payload)
        parts = (data.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
        raw_json = "\n".join(
            str(p.get("text", "")) for p in parts if isinstance(p, dict) and not p.get("thought")
        ).strip()
        try:
            parsed = json.loads(raw_json)
            if not isinstance(parsed, dict):
                raise ValueError("Expected JSON object")
            return AssessmentReasoningCritique(
                provider_name=self.provider_name,
                model_name=self.model_name,
                mode="GEMINI_ADVISORY_CRITIQUE",
                advisory_feedback=str(parsed.get("advisory_feedback") or raw_json[:400]),
                reasoning_strengths=tuple(str(x) for x in parsed.get("reasoning_strengths", [])[:4]),
                next_practice_hint=str(parsed.get("next_practice_hint") or "Review missing rubric concepts."),
            )
        except Exception:
            return AssessmentReasoningCritique(
                provider_name=self.provider_name,
                model_name=self.model_name,
                mode="GEMINI_ADVISORY_CRITIQUE",
                advisory_feedback=raw_json[:400] or "Advisory feedback recorded.",
                reasoning_strengths=(),
                next_practice_hint=f"Focus next on: {', '.join(missing_concepts[:3]) or 'verification steps'}.",
            )


# ---------------------------------------------------------------------------
# Role 5: Optional Reranking Providers
# ---------------------------------------------------------------------------


class RerankingProvider(Protocol):
    """Protocol for optional retrieval reranking over RetrievedChunk candidates."""

    @property
    def provider_name(self) -> str: ...

    @property
    def model_name(self) -> str: ...

    def rerank(self, query: str, chunks: Sequence[RetrievedChunk], *, top_k: int = 4) -> list[RetrievedChunk]: ...


class DeterministicLexicalReranker:
    """Deterministic lexical overlap + similarity reranker safe for offline use."""

    @property
    def provider_name(self) -> str:
        return "deterministic_lexical"

    @property
    def model_name(self) -> str:
        return "lexical-cosine-blend-v1"

    def rerank(self, query: str, chunks: Sequence[RetrievedChunk], *, top_k: int = 4) -> list[RetrievedChunk]:
        q_terms = {t for t in str(query or "").lower().split() if len(t) >= 3}
        if not q_terms or not chunks:
            return list(chunks[:top_k])

        def _score(ch: RetrievedChunk) -> tuple[float, float]:
            haystack = f"{ch.title} {ch.chunk_text}".lower()
            overlap = sum(1 for t in q_terms if t in haystack) / max(1, len(q_terms))
            primary_bonus = 0.05 if ch.epistemic_layer == "PRIMARY_SOURCE_TEXT" else 0.0
            blended = (0.7 * float(ch.similarity_score)) + (0.3 * overlap) + primary_bonus
            return (blended, float(ch.similarity_score))

        ranked = sorted(chunks, key=_score, reverse=True)
        return ranked[: max(1, int(top_k))]


# ---------------------------------------------------------------------------
# Per-Learner Token-Bucket Rate Limiter & Safe Request Audit Helper
# ---------------------------------------------------------------------------


class TokenBucketRateLimiter:
    """Thread-safe in-memory per-learner token-bucket limiter for compute endpoints."""

    def __init__(
        self,
        *,
        capacity: float = DEFAULT_RATE_LIMIT_CAPACITY,
        refill_per_second: float = DEFAULT_RATE_LIMIT_REFILL_PER_SECOND,
    ) -> None:
        self.capacity = max(1.0, float(capacity))
        self.refill_per_second = max(0.01, float(refill_per_second))
        self._buckets: dict[str, tuple[float, float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str, *, cost: float = 1.0, now: float | None = None) -> tuple[bool, float]:
        """Return `(allowed, retry_after_seconds)` for caller `key`."""
        ts = float(now if now is not None else time.monotonic())
        req_cost = max(0.0, float(cost))
        with self._lock:
            tokens, last_ts = self._buckets.get(key, (self.capacity, ts))
            elapsed = max(0.0, ts - last_ts)
            tokens = min(self.capacity, tokens + elapsed * self.refill_per_second)
            if tokens >= req_cost:
                tokens -= req_cost
                self._buckets[key] = (tokens, ts)
                return True, 0.0
            self._buckets[key] = (tokens, ts)
            deficit = req_cost - tokens
            retry_after = math.ceil(deficit / self.refill_per_second)
            return False, max(1.0, float(retry_after))


# ---------------------------------------------------------------------------
# Unified Runtime Provider Registry (All 5 Roles)
# ---------------------------------------------------------------------------


@dataclass
class RuntimeProviderRegistry:
    """Independently configurable 5-role AI runtime provider registry with zero secret exposure."""

    config: ProviderConfig
    embedding_provider: EmbeddingProvider
    generation_provider: GenerationProvider
    extraction_provider: StructuredExtractionProvider
    assessment_provider: AssessmentReasoningProvider
    reranking_provider: RerankingProvider
    extraction_provider_name: str = "deterministic_heuristic"
    assessment_provider_name: str = "deterministic_rubric"
    reranking_provider_name: str = "deterministic_lexical"
    rate_limiter: TokenBucketRateLimiter = field(default_factory=TokenBucketRateLimiter)

    @classmethod
    def from_env(
        cls,
        environ: Mapping[str, str] | None = None,
        *,
        dotenv_path: Path | str | None = None,
        load_dotenv: bool | None = None,
        http_post_json: HttpPostJsonFn | None = None,
        adc_token_provider: Callable[[], str] | None = None,
        rate_limit_capacity: float = DEFAULT_RATE_LIMIT_CAPACITY,
    ) -> "RuntimeProviderRegistry":
        cfg = ProviderConfig.from_env(environ, dotenv_path=dotenv_path, load_dotenv=load_dotenv)
        env = dict(os.environ if environ is None else environ)
        if dotenv_path is not None or (environ is None and load_dotenv is not False):
            dotenv_vals = load_dotenv_file(DEFAULT_DOTENV_PATH if dotenv_path is None else dotenv_path)
            env = {**dotenv_vals, **env}

        emb = create_embedding_provider(
            cfg,
            adc_token_provider=adc_token_provider,
            http_post_json=http_post_json,
        )
        gen = create_generation_provider(
            cfg,
            adc_token_provider=adc_token_provider,
            http_post_json=http_post_json,
        )

        ext_mode = (env.get("AI_LEARNING_EXTRACTION_PROVIDER") or "deterministic_heuristic").strip().lower()
        ext_model = (env.get("AI_LEARNING_EXTRACTION_MODEL") or "gemini-3.8-flash").strip()
        if ext_mode == "gemini":
            ext_prov: StructuredExtractionProvider = GeminiStructuredExtractionProvider(
                api_key=None if cfg.use_vertex_ai else cfg.gemini_api_key,
                model_name=ext_model,
                vertex_project=cfg.vertex_project,
                vertex_location=cfg.vertex_location,
                use_vertex_ai=cfg.use_vertex_ai,
                adc_token_provider=adc_token_provider,
                http_post_json=http_post_json,
            )
        else:
            ext_prov = DeterministicStructuredExtractionProvider()

        assess_mode = (env.get("AI_LEARNING_ASSESSMENT_PROVIDER") or "deterministic_rubric").strip().lower()
        assess_model = (env.get("AI_LEARNING_ASSESSMENT_MODEL") or "gemini-3.8-flash").strip()
        if assess_mode == "gemini":
            assess_prov: AssessmentReasoningProvider = GeminiAssessmentReasoningProvider(
                api_key=None if cfg.use_vertex_ai else cfg.gemini_api_key,
                model_name=assess_model,
                vertex_project=cfg.vertex_project,
                vertex_location=cfg.vertex_location,
                use_vertex_ai=cfg.use_vertex_ai,
                adc_token_provider=adc_token_provider,
                http_post_json=http_post_json,
            )
        else:
            assess_prov = DeterministicAssessmentReasoningProvider()

        rerank_mode = (env.get("AI_LEARNING_RERANK_PROVIDER") or "deterministic_lexical").strip().lower()
        rerank_prov: RerankingProvider = DeterministicLexicalReranker()

        return cls(
            config=cfg,
            embedding_provider=emb,
            generation_provider=gen,
            extraction_provider=ext_prov,
            assessment_provider=assess_prov,
            reranking_provider=rerank_prov,
            extraction_provider_name=ext_mode,
            assessment_provider_name=assess_mode,
            reranking_provider_name=rerank_mode,
            rate_limiter=TokenBucketRateLimiter(capacity=rate_limit_capacity),
        )

    def get_provider_health(self) -> dict[str, Any]:
        """Return complete non-secret configuration and readiness across all 5 provider roles."""
        safe = self.config.to_safe_dict()
        return {
            "overall_offline_safe": True,
            "roles": {
                "embeddings": {
                    "provider": self.embedding_provider.provider_name,
                    "model": self.embedding_provider.model_name,
                    "dimensions": self.embedding_provider.dimensions,
                    "is_semantic": self.embedding_provider.is_semantic,
                    "configured": self.config.has_embedding_credentials(),
                },
                "text_generation": {
                    "provider": self.generation_provider.provider_name,
                    "model": self.generation_provider.model_name,
                    "configured": self.generation_provider.is_configured(),
                    "fallback_mode": "retrieval_only",
                },
                "structured_extraction": {
                    "provider": self.extraction_provider.provider_name,
                    "model": self.extraction_provider.model_name,
                    "configured": self.extraction_provider.is_configured(),
                },
                "assessment": {
                    "provider": self.assessment_provider.provider_name,
                    "model": self.assessment_provider.model_name,
                    "configured": self.assessment_provider.is_configured(),
                    "deterministic_rubric_enforced": True,
                },
                "reranking": {
                    "provider": self.reranking_provider.provider_name,
                    "model": self.reranking_provider.model_name,
                    "configured": True,
                },
            },
            "vertex_ai": safe["vertex_ai"],
            "credential_status": safe["credential_status"],
            "rate_limit": {
                "capacity_tokens": self.rate_limiter.capacity,
                "refill_per_second": self.rate_limiter.refill_per_second,
            },
            "resilience_policy": {
                "max_retries": DEFAULT_HTTP_MAX_RETRIES,
                "timeout_seconds": DEFAULT_REQUEST_TIMEOUT_SECONDS,
                "max_context_chars": DEFAULT_MAX_CONTEXT_CHARS,
                "secret_redaction": True,
            },
        }


# ---------------------------------------------------------------------------
# Semantic Embedding Experiment (Isolated DB + Isolated Chroma Collection)
# ---------------------------------------------------------------------------


DEFAULT_BENCHMARK_QUERIES: tuple[dict[str, Any], ...] = (
    {
        "query_id": "bench_q1_backprop_chain_rule",
        "query": "How does reverse-mode automatic differentiation use the chain rule to train hidden weights?",
        "expected_resource_ids": ["res_24d64fe06f34c722"],  # Wikipedia Backpropagation
    },
    {
        "query_id": "bench_q2_dropout_coadaptation",
        "query": "How does randomly omitting hidden units prevent feature co-adaptation and reduce overfitting?",
        "expected_resource_ids": ["res_ab5dba0c12050d69"],  # Dropout arXiv abstract
    },
    {
        "query_id": "bench_q3_resnet_degradation",
        "query": "Why do identity shortcut mappings solve deep network training degradation rather than overfitting?",
        "expected_resource_ids": ["res_200d1687405c7db9"],  # Deep Residual Learning arXiv
    },
    {
        "query_id": "bench_q4_bahdanau_alignment",
        "query": "How does soft search in neural machine translation overcome fixed-length encoder vector bottlenecks?",
        "expected_resource_ids": ["res_0b4b872c018ccdcc"],  # Bahdanau Attention arXiv
    },
    {
        "query_id": "bench_q5_transformer_parallel",
        "query": "What neural sequence transduction architecture eliminates recurrence and convolutions in favor of self-attention?",
        "expected_resource_ids": ["res_a475a00509c48269"],  # Attention Is All You Need arXiv
    },
    {
        "query_id": "bench_q6_boltzmann_energy",
        "query": "How does a stochastic network define state probability from symmetric weights and thermal equilibrium?",
        "expected_resource_ids": ["res_dd13dd0076cd4a6e"],  # Wikipedia Boltzmann machine
    },
)


def _evaluate_retrieval_provider_on_copy(
    *,
    chunks: list[dict[str, Any]],
    source_db_path: Path,
    embedding_provider: EmbeddingProvider,
    collection_name: str,
    queries: Sequence[dict[str, Any]],
    top_k: int = 3,
    batch_size: int = 6,
) -> dict[str, Any]:
    """Index active chunks into an isolated temporary Chroma store and score benchmark queries."""
    with tempfile.TemporaryDirectory(prefix="task038_emb_bench_") as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        isolated_db = tmp_dir / "bench.sqlite"
        shutil.copy2(source_db_path, isolated_db)
        isolated_chroma = tmp_dir / "chroma"
        vs = ChromaPersistentVectorStore(
            isolated_chroma,
            collection_name=collection_name,
            create_if_missing=True,
        )

        texts = [str(c["chunk_text"]) for c in chunks]
        chunk_ids = [str(c["chunk_id"]) for c in chunks]
        total_ingest_tokens = sum(estimate_token_count(t) for t in texts)

        t_index_start = time.perf_counter()
        all_vectors: list[list[float]] = []
        for idx in range(0, len(texts), max(1, int(batch_size))):
            batch = texts[idx : idx + max(1, int(batch_size))]
            all_vectors.extend(embedding_provider.embed_texts(batch))
        index_latency_ms = round((time.perf_counter() - t_index_start) * 1000.0, 2)

        metadatas = [
            {
                "chunk_id": str(c["chunk_id"]),
                "resource_id": str(c["resource_id"]),
                "version_id": str(c["version_id"]),
                "source_id": str(c["source_id"]),
                "epistemic_layer": str(c["epistemic_layer"]),
                "content_origin": str(c["content_origin"]),
                "embedding_provider": embedding_provider.provider_name,
                "embedding_model": embedding_provider.model_name,
                "embedding_dimensions": int(embedding_provider.dimensions),
            }
            for c in chunks
        ]
        vs.upsert_chunks(
            chunk_ids=chunk_ids,
            embeddings=all_vectors,
            documents=texts,
            metadatas=metadatas,
        )

        # Load valid resource IDs and chunk IDs from isolated SQLite copy for citation verification
        conn = sqlite3.connect(f"file:{isolated_db.resolve()}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        try:
            valid_chunk_res = {
                str(r["chunk_id"]): str(r["resource_id"])
                for r in conn.execute("SELECT chunk_id, resource_id FROM knowledge_chunks WHERE lifecycle_state = 'ACTIVE'").fetchall()
            }
        finally:
            conn.close()

        recall_at_1_hits = 0
        recall_at_k_hits = 0
        precision_sum = 0.0
        mrr_sum = 0.0
        valid_citation_hits = 0
        total_returned_hits = 0
        total_query_tokens = 0
        latencies_ms: list[float] = []
        per_query_results: list[dict[str, Any]] = []

        for qspec in queries:
            q_text = str(qspec["query"])
            expected_res = set(str(r) for r in qspec.get("expected_resource_ids", []))
            total_query_tokens += estimate_token_count(q_text)

            tq0 = time.perf_counter()
            q_vec = embedding_provider.embed_query(q_text)
            hits = vs.query_similar(q_vec, top_k=top_k)
            q_lat_ms = round((time.perf_counter() - tq0) * 1000.0, 2)
            latencies_ms.append(q_lat_ms)

            hit_resource_ids: list[str] = []
            relevant_positions: list[int] = []
            for rank, hit in enumerate(hits, start=1):
                cid = str(hit["chunk_id"])
                rid = str((hit.get("metadata") or {}).get("resource_id") or "")
                total_returned_hits += 1
                if cid in valid_chunk_res and valid_chunk_res[cid] == rid:
                    valid_citation_hits += 1
                hit_resource_ids.append(rid)
                if rid in expected_res:
                    relevant_positions.append(rank)

            if 1 in relevant_positions:
                recall_at_1_hits += 1
            if relevant_positions:
                recall_at_k_hits += 1
                mrr_sum += 1.0 / relevant_positions[0]
            prec_k = (len(relevant_positions) / len(hits)) if hits else 0.0
            precision_sum += prec_k
            per_query_results.append(
                {
                    "query_id": qspec["query_id"],
                    "expected_resource_ids": sorted(expected_res),
                    "top_hit_chunk_ids": [h["chunk_id"] for h in hits],
                    "top_hit_resource_ids": hit_resource_ids,
                    "top_scores": [round(float(h["cosine_similarity"]), 4) for h in hits],
                    "hit_at_1": 1 in relevant_positions,
                    "hit_at_k": bool(relevant_positions),
                    "precision_at_k": round(prec_k, 4),
                    "latency_ms": q_lat_ms,
                }
            )

        n_q = max(1, len(queries))
        avg_lat = round(sum(latencies_ms) / n_q, 2)
        cit_correctness = round(valid_citation_hits / max(1, total_returned_hits), 4)
        # Approximate Gemini embedding pricing ($0.15 per 1M tokens baseline reference) vs $0 local
        est_cost_per_1m_usd = 0.0 if embedding_provider.provider_name == "local_deterministic" else 0.15
        est_ingest_cost_usd = round((total_ingest_tokens / 1_000_000.0) * est_cost_per_1m_usd, 8)
        est_query_cost_usd = round(((total_query_tokens / n_q) / 1_000_000.0) * est_cost_per_1m_usd, 8)

        return {
            "provider_name": embedding_provider.provider_name,
            "model_name": embedding_provider.model_name,
            "dimensions": int(embedding_provider.dimensions),
            "is_semantic": bool(embedding_provider.is_semantic),
            "indexed_chunks": len(chunks),
            "top_k": top_k,
            "recall_at_1": round(recall_at_1_hits / n_q, 4),
            f"recall_at_{top_k}": round(recall_at_k_hits / n_q, 4),
            f"precision_at_{top_k}": round(precision_sum / n_q, 4),
            "mrr": round(mrr_sum / n_q, 4),
            "citation_correctness_rate": cit_correctness,
            "indexing_latency_ms": index_latency_ms,
            "avg_query_latency_ms": avg_lat,
            "estimated_ingest_tokens": total_ingest_tokens,
            "estimated_avg_query_tokens": round(total_query_tokens / n_q, 2),
            "estimated_ingest_cost_usd": est_ingest_cost_usd,
            "estimated_cost_per_query_usd": est_query_cost_usd,
            "cost_basis_note": (
                "Local CPU hashing ($0 external API cost)"
                if embedding_provider.provider_name == "local_deterministic"
                else "Reference rate $0.15 / 1M input tokens (estimate based on ~4 chars/token)"
            ),
            "per_query_results": per_query_results,
        }


def run_semantic_embedding_experiment(
    *,
    source_db_path: Path | str = DEFAULT_RUNTIME_DB_PATH,
    semantic_provider: EmbeddingProvider | None = None,
    queries: Sequence[dict[str, Any]] = DEFAULT_BENCHMARK_QUERIES,
    top_k: int = 3,
    dimensions: int = 128,
) -> dict[str, Any]:
    """Compare deterministic token-hash baseline vs configured semantic embedding on an isolated copy."""
    db_path = Path(source_db_path)
    conn = sqlite3.connect(f"file:{db_path.resolve()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        chunks = [
            dict(r)
            for r in conn.execute(
                """
                SELECT chunk_id, resource_id, version_id, source_id, chunk_text, epistemic_layer, content_origin
                  FROM knowledge_chunks
                 WHERE lifecycle_state = 'ACTIVE'
                 ORDER BY resource_id ASC, chunk_index ASC
                """
            ).fetchall()
        ]
    finally:
        conn.close()

    det_provider = DeterministicHashEmbeddingProvider(dimensions=dimensions)
    det_metrics = _evaluate_retrieval_provider_on_copy(
        chunks=chunks,
        source_db_path=db_path,
        embedding_provider=det_provider,
        collection_name="bench_deterministic_v1",
        queries=queries,
        top_k=top_k,
    )

    sem_metrics: dict[str, Any] | None = None
    sem_status = "NOT_VERIFIED"
    sem_error: str | None = None

    if semantic_provider is not None:
        try:
            sem_metrics = _evaluate_retrieval_provider_on_copy(
                chunks=chunks,
                source_db_path=db_path,
                embedding_provider=semantic_provider,
                collection_name="bench_semantic_v1",
                queries=queries,
                top_k=top_k,
            )
            sem_status = "VERIFIED"
        except Exception as exc:
            sem_status = "FAILED"
            sem_error = redact_secrets(str(exc), [])

    comparison: dict[str, Any] = {
        "experiment_id": "task038_semantic_vs_deterministic_embedding_benchmark",
        "executed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_database": str(db_path),
        "runtime_database_mutated": False,
        "runtime_chroma_mutated": False,
        "query_count": len(queries),
        "top_k": top_k,
        "deterministic_baseline": det_metrics,
        "semantic_validation_status": sem_status,
        "semantic_candidate": sem_metrics,
        "semantic_error": sem_error,
    }
    if sem_metrics is not None:
        comparison["delta_summary"] = {
            "recall_at_1_delta": round(sem_metrics["recall_at_1"] - det_metrics["recall_at_1"], 4),
            f"recall_at_{top_k}_delta": round(
                sem_metrics[f"recall_at_{top_k}"] - det_metrics[f"recall_at_{top_k}"], 4
            ),
            f"precision_at_{top_k}_delta": round(
                sem_metrics[f"precision_at_{top_k}"] - det_metrics[f"precision_at_{top_k}"], 4
            ),
            "mrr_delta": round(sem_metrics["mrr"] - det_metrics["mrr"], 4),
            "query_latency_delta_ms": round(
                sem_metrics["avg_query_latency_ms"] - det_metrics["avg_query_latency_ms"], 2
            ),
        }
    return comparison
