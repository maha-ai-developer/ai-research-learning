"""Product Experience Services: Learner Profiles, Knowledge Diagnosis, Multi-Perspective Math, Learning Lab & Backup (Task 038).

Implements Personal-first, Public-ready, Web-first, Mobile-ready product capabilities on top of
Tasks 034-037 without duplicating LearningPlannerAgent, TeachingAgent, AssessmentAgent, or
LearningProgressStore.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sqlite3
from typing import Any, Mapping, Optional, Sequence

from .platform import (
    DEFAULT_LEARNER_ID,
    ExplanationDepth,
    PlatformValidationError,
    validate_learning_goal,
)


ACCOUNT_STAGE_CURRENT = "STAGE_1_PERSONAL"
VALID_USER_ROLES = ("learner", "curator", "admin")
VALID_ACCOUNT_STAGES = (
    "STAGE_1_PERSONAL",
    "STAGE_2_AUTHENTICATED_ACCOUNTS",
    "STAGE_3_MULTI_USER_PUBLIC",
    "STAGE_4_COMMUNITY_COLLABORATION",
)

PRODUCT_STATE_MIGRATIONS: tuple[tuple[int, str, str], ...] = (
    (
        1,
        "0001_product_profiles_and_goals",
        """
        CREATE TABLE IF NOT EXISTS learner_profiles (
            learner_id TEXT PRIMARY KEY,
            display_name TEXT NOT NULL,
            account_stage TEXT NOT NULL DEFAULT 'STAGE_1_PERSONAL',
            auth_provider TEXT NOT NULL DEFAULT 'local_stage1',
            external_subject_id TEXT,
            role TEXT NOT NULL DEFAULT 'learner',
            existing_knowledge_json TEXT NOT NULL DEFAULT '{}',
            preferred_explanation_depth TEXT NOT NULL DEFAULT 'intermediate',
            theme TEXT NOT NULL DEFAULT 'light',
            preferences_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS learner_goals (
            goal_id TEXT PRIMARY KEY,
            learner_id TEXT NOT NULL,
            goal_text TEXT NOT NULL,
            existing_knowledge_json TEXT NOT NULL DEFAULT '{}',
            desired_depth TEXT NOT NULL DEFAULT 'research_level',
            curriculum_id TEXT,
            status TEXT NOT NULL DEFAULT 'ACTIVE',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_learner_goals_owner
            ON learner_goals(learner_id, updated_at DESC);
        """,
    ),
    (
        2,
        "0002_diagnostics_lab_and_audit",
        """
        CREATE TABLE IF NOT EXISTS learner_diagnostic_sessions (
            diagnostic_id TEXT PRIMARY KEY,
            learner_id TEXT NOT NULL,
            goal_id TEXT,
            curriculum_id TEXT,
            questions_json TEXT NOT NULL,
            responses_json TEXT NOT NULL DEFAULT '{}',
            domain_scores_json TEXT NOT NULL DEFAULT '{}',
            identified_gaps_json TEXT NOT NULL DEFAULT '[]',
            recommended_start_lesson_id TEXT,
            recommended_depth TEXT,
            summary_text TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'IN_PROGRESS',
            created_at TEXT NOT NULL,
            completed_at TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_learner_diag_owner
            ON learner_diagnostic_sessions(learner_id, created_at DESC);

        CREATE TABLE IF NOT EXISTS learner_lab_experiments (
            experiment_id TEXT PRIMARY KEY,
            learner_id TEXT NOT NULL,
            curriculum_id TEXT,
            lesson_id TEXT,
            preset_id TEXT NOT NULL,
            parameters_json TEXT NOT NULL,
            result_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_learner_lab_owner
            ON learner_lab_experiments(learner_id, created_at DESC);

        CREATE TABLE IF NOT EXISTS api_audit_logs (
            log_id TEXT PRIMARY KEY,
            learner_id TEXT,
            method TEXT NOT NULL,
            path TEXT NOT NULL,
            status_code INTEGER NOT NULL,
            latency_ms REAL NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_api_audit_created
            ON api_audit_logs(created_at DESC);
        """,
    ),
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _clean_learner_id(raw: Any) -> str:
    cleaned = str(raw or DEFAULT_LEARNER_ID).strip()
    if not cleaned:
        return DEFAULT_LEARNER_ID
    if len(cleaned) > 80 or any(ch.isspace() for ch in cleaned):
        raise PlatformValidationError(
            "INVALID_LEARNER_ID",
            "learner_id must be a non-empty identifier without whitespace (max 80 chars).",
            {"learner_id": raw},
        )
    return cleaned


def assert_learner_ownership(
    *,
    target_learner_id: str,
    acting_learner_id: str | None,
    resource_type: str = "learner record",
) -> None:
    """Enforce ownership isolation whenever an acting principal is specified (`X-Learner-Id`)."""
    if acting_learner_id is None or not acting_learner_id.strip():
        return
    actor = _clean_learner_id(acting_learner_id)
    target = _clean_learner_id(target_learner_id)
    if actor != target:
        raise PlatformValidationError(
            "LEARNER_ACCESS_FORBIDDEN",
            f"Acting learner '{actor}' is not authorized to access or mutate {resource_type} owned by '{target}'.",
            {"acting_learner_id": actor, "owner_learner_id": target, "resource_type": resource_type},
        )


@dataclass(frozen=True)
class LearnerProfile:
    """Personal-first, multi-user-ready learner profile and identity contract."""

    learner_id: str
    display_name: str
    account_stage: str = ACCOUNT_STAGE_CURRENT
    auth_provider: str = "local_stage1"
    external_subject_id: Optional[str] = None
    role: str = "learner"
    existing_knowledge: dict[str, str] = field(default_factory=dict)
    preferred_explanation_depth: str = ExplanationDepth.INTERMEDIATE.value
    theme: str = "light"
    preferences: dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ProductStateStore:
    """Forward-only SQLite store for Task 038 learner profiles, goals, diagnostics, labs, and audit logs."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path).resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.apply_migrations()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        return conn

    @staticmethod
    def _checksum(sql: str) -> str:
        normalized = "\n".join(line.strip() for line in sql.strip().splitlines() if line.strip())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    def apply_migrations(self) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS product_schema_migrations (
                        version INTEGER PRIMARY KEY,
                        name TEXT NOT NULL,
                        checksum TEXT NOT NULL,
                        applied_at TEXT NOT NULL
                    );
                    """
                )
                rows = conn.execute(
                    "SELECT version, name, checksum, applied_at FROM product_schema_migrations ORDER BY version"
                ).fetchall()
                existing = {int(r["version"]): dict(r) for r in rows}
                for ver, name, sql in PRODUCT_STATE_MIGRATIONS:
                    csum = self._checksum(sql)
                    if ver in existing:
                        if existing[ver]["checksum"] != csum or existing[ver]["name"] != name:
                            raise PlatformValidationError(
                                "PRODUCT_MIGRATION_CHECKSUM_MISMATCH",
                                f"Product migration v{ver} ({name}) checksum mismatch.",
                                {"version": ver},
                            )
                        continue
                    conn.executescript(sql)
                    conn.execute(
                        "INSERT INTO product_schema_migrations (version, name, checksum, applied_at) VALUES (?, ?, ?, ?)",
                        (ver, name, csum, _utc_now()),
                    )
            return self.list_migrations()
        finally:
            conn.close()

    def list_migrations(self) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT version, name, checksum, applied_at FROM product_schema_migrations ORDER BY version"
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # --- Learner Profile CRUD ---

    def get_or_create_profile(self, learner_id: str) -> LearnerProfile:
        cleaned = _clean_learner_id(learner_id)
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM learner_profiles WHERE learner_id = ?",
                (cleaned,),
            ).fetchone()
            if row is not None:
                return self._profile_from_row(row)
            now = _utc_now()
            display = "Platform Owner (Personal Learner)" if cleaned in ("default_learner", DEFAULT_LEARNER_ID) else cleaned
            with conn:
                conn.execute(
                    """
                    INSERT INTO learner_profiles (
                        learner_id, display_name, account_stage, auth_provider,
                        external_subject_id, role, existing_knowledge_json,
                        preferred_explanation_depth, theme, preferences_json,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cleaned,
                        display,
                        ACCOUNT_STAGE_CURRENT,
                        "local_stage1",
                        None,
                        "learner",
                        "{}",
                        ExplanationDepth.INTERMEDIATE.value,
                        "light",
                        "{}",
                        now,
                        now,
                    ),
                )
            row = conn.execute("SELECT * FROM learner_profiles WHERE learner_id = ?", (cleaned,)).fetchone()
            assert row is not None
            return self._profile_from_row(row)
        finally:
            conn.close()

    def update_profile(
        self,
        learner_id: str,
        *,
        display_name: Optional[str] = None,
        existing_knowledge: Optional[Mapping[str, str]] = None,
        preferred_explanation_depth: Optional[str] = None,
        theme: Optional[str] = None,
        preferences: Optional[Mapping[str, Any]] = None,
    ) -> LearnerProfile:
        profile = self.get_or_create_profile(learner_id)
        new_name = str(display_name).strip() if display_name is not None else profile.display_name
        if not new_name or len(new_name) > 120:
            raise PlatformValidationError("INVALID_DISPLAY_NAME", "display_name must be 1-120 characters.")
        new_depth = str(preferred_explanation_depth or profile.preferred_explanation_depth).strip().lower()
        valid_depths = {d.value for d in ExplanationDepth}
        if new_depth not in valid_depths:
            raise PlatformValidationError(
                "INVALID_EXPLANATION_DEPTH",
                f"preferred_explanation_depth must be one of {sorted(valid_depths)}.",
            )
        new_theme = str(theme or profile.theme).strip().lower()
        if new_theme not in ("light", "dark"):
            raise PlatformValidationError("INVALID_THEME", "theme must be 'light' or 'dark'.")
        new_knowledge = dict(existing_knowledge) if existing_knowledge is not None else dict(profile.existing_knowledge)
        new_prefs = dict(preferences) if preferences is not None else dict(profile.preferences)
        now = _utc_now()
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    UPDATE learner_profiles
                       SET display_name = ?,
                           existing_knowledge_json = ?,
                           preferred_explanation_depth = ?,
                           theme = ?,
                           preferences_json = ?,
                           updated_at = ?
                     WHERE learner_id = ?
                    """,
                    (
                        new_name,
                        json.dumps(new_knowledge, ensure_ascii=False),
                        new_depth,
                        new_theme,
                        json.dumps(new_prefs, ensure_ascii=False),
                        now,
                        profile.learner_id,
                    ),
                )
            row = conn.execute("SELECT * FROM learner_profiles WHERE learner_id = ?", (profile.learner_id,)).fetchone()
            assert row is not None
            return self._profile_from_row(row)
        finally:
            conn.close()

    @staticmethod
    def _profile_from_row(row: sqlite3.Row) -> LearnerProfile:
        return LearnerProfile(
            learner_id=str(row["learner_id"]),
            display_name=str(row["display_name"]),
            account_stage=str(row["account_stage"]),
            auth_provider=str(row["auth_provider"]),
            external_subject_id=row["external_subject_id"],
            role=str(row["role"]),
            existing_knowledge=json.loads(str(row["existing_knowledge_json"] or "{}")),
            preferred_explanation_depth=str(row["preferred_explanation_depth"]),
            theme=str(row["theme"]),
            preferences=json.loads(str(row["preferences_json"] or "{}")),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    # --- Learning Goals ---

    def create_goal(
        self,
        *,
        learner_id: str,
        goal_text: str,
        existing_knowledge: Optional[Mapping[str, Any]] = None,
        desired_depth: str = "research_level",
        curriculum_id: Optional[str] = None,
    ) -> dict[str, Any]:
        cleaned_learner = _clean_learner_id(learner_id)
        self.get_or_create_profile(cleaned_learner)
        cleaned_goal = validate_learning_goal(goal_text)
        cleaned_depth = str(desired_depth or "research_level").strip().lower()
        valid_depths = {d.value for d in ExplanationDepth}
        if cleaned_depth not in valid_depths:
            raise PlatformValidationError(
                "INVALID_EXPLANATION_DEPTH",
                f"desired_depth must be one of {sorted(valid_depths)}.",
            )
        now = _utc_now()
        gid_hash = hashlib.sha256(f"{cleaned_learner}:{cleaned_goal}:{now}".encode("utf-8")).hexdigest()[:12]
        goal_id = f"goal_{gid_hash}"
        ek = {str(k): str(v) for k, v in (existing_knowledge or {}).items()}
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO learner_goals (
                        goal_id, learner_id, goal_text, existing_knowledge_json,
                        desired_depth, curriculum_id, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
                    """,
                    (
                        goal_id,
                        cleaned_learner,
                        cleaned_goal,
                        json.dumps(ek, ensure_ascii=False),
                        cleaned_depth,
                        curriculum_id,
                        now,
                        now,
                    ),
                )
            return self.get_goal(goal_id)  # type: ignore[return-value]
        finally:
            conn.close()

    def get_goal(self, goal_id: str) -> Optional[dict[str, Any]]:
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM learner_goals WHERE goal_id = ?", (goal_id,)).fetchone()
            if row is None:
                return None
            return {
                "goal_id": str(row["goal_id"]),
                "learner_id": str(row["learner_id"]),
                "goal_text": str(row["goal_text"]),
                "existing_knowledge": json.loads(str(row["existing_knowledge_json"] or "{}")),
                "desired_depth": str(row["desired_depth"]),
                "curriculum_id": row["curriculum_id"],
                "status": str(row["status"]),
                "created_at": str(row["created_at"]),
                "updated_at": str(row["updated_at"]),
            }
        finally:
            conn.close()

    def link_goal_curriculum(self, goal_id: str, curriculum_id: str) -> None:
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    "UPDATE learner_goals SET curriculum_id = ?, updated_at = ? WHERE goal_id = ?",
                    (curriculum_id, _utc_now(), goal_id),
                )
        finally:
            conn.close()

    def list_goals(self, learner_id: str, *, limit: int = 20) -> list[dict[str, Any]]:
        cleaned = _clean_learner_id(learner_id)
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM learner_goals WHERE learner_id = ? ORDER BY updated_at DESC LIMIT ?",
                (cleaned, max(1, int(limit))),
            ).fetchall()
            return [
                {
                    "goal_id": str(r["goal_id"]),
                    "learner_id": str(r["learner_id"]),
                    "goal_text": str(r["goal_text"]),
                    "existing_knowledge": json.loads(str(r["existing_knowledge_json"] or "{}")),
                    "desired_depth": str(r["desired_depth"]),
                    "curriculum_id": r["curriculum_id"],
                    "status": str(r["status"]),
                    "created_at": str(r["created_at"]),
                    "updated_at": str(r["updated_at"]),
                }
                for r in rows
            ]
        finally:
            conn.close()

    # --- Diagnostic Sessions ---

    def save_diagnostic(self, payload: Mapping[str, Any]) -> None:
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO learner_diagnostic_sessions (
                        diagnostic_id, learner_id, goal_id, curriculum_id,
                        questions_json, responses_json, domain_scores_json,
                        identified_gaps_json, recommended_start_lesson_id,
                        recommended_depth, summary_text, status, created_at, completed_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(diagnostic_id) DO UPDATE SET
                        responses_json = excluded.responses_json,
                        domain_scores_json = excluded.domain_scores_json,
                        identified_gaps_json = excluded.identified_gaps_json,
                        recommended_start_lesson_id = excluded.recommended_start_lesson_id,
                        recommended_depth = excluded.recommended_depth,
                        summary_text = excluded.summary_text,
                        status = excluded.status,
                        completed_at = excluded.completed_at
                    """,
                    (
                        payload["diagnostic_id"],
                        payload["learner_id"],
                        payload.get("goal_id"),
                        payload.get("curriculum_id"),
                        json.dumps(payload["questions"], ensure_ascii=False),
                        json.dumps(payload.get("responses", {}), ensure_ascii=False),
                        json.dumps(payload.get("domain_scores", {}), ensure_ascii=False),
                        json.dumps(payload.get("identified_gaps", []), ensure_ascii=False),
                        payload.get("recommended_start_lesson_id"),
                        payload.get("recommended_depth"),
                        payload.get("summary_text", ""),
                        payload.get("status", "IN_PROGRESS"),
                        payload["created_at"],
                        payload.get("completed_at"),
                    ),
                )
        finally:
            conn.close()

    def get_diagnostic(self, diagnostic_id: str) -> Optional[dict[str, Any]]:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM learner_diagnostic_sessions WHERE diagnostic_id = ?",
                (diagnostic_id,),
            ).fetchone()
            if row is None:
                return None
            return {
                "diagnostic_id": str(row["diagnostic_id"]),
                "learner_id": str(row["learner_id"]),
                "goal_id": row["goal_id"],
                "curriculum_id": row["curriculum_id"],
                "questions": json.loads(str(row["questions_json"])),
                "responses": json.loads(str(row["responses_json"] or "{}")),
                "domain_scores": json.loads(str(row["domain_scores_json"] or "{}")),
                "identified_gaps": json.loads(str(row["identified_gaps_json"] or "[]")),
                "recommended_start_lesson_id": row["recommended_start_lesson_id"],
                "recommended_depth": row["recommended_depth"],
                "summary_text": str(row["summary_text"] or ""),
                "status": str(row["status"]),
                "created_at": str(row["created_at"]),
                "completed_at": row["completed_at"],
            }
        finally:
            conn.close()

    def list_diagnostics_for_learner(self, learner_id: str, *, limit: int = 10) -> list[dict[str, Any]]:
        cleaned = _clean_learner_id(learner_id)
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT diagnostic_id FROM learner_diagnostic_sessions WHERE learner_id = ? ORDER BY created_at DESC LIMIT ?",
                (cleaned, max(1, int(limit))),
            ).fetchall()
            out: list[dict[str, Any]] = []
            for r in rows:
                d = self.get_diagnostic(str(r["diagnostic_id"]))
                if d is not None:
                    out.append(d)
            return out
        finally:
            conn.close()

    # --- Learning Lab History ---

    def save_lab_experiment(self, record: Mapping[str, Any]) -> None:
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO learner_lab_experiments (
                        experiment_id, learner_id, curriculum_id, lesson_id,
                        preset_id, parameters_json, result_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record["experiment_id"],
                        record["learner_id"],
                        record.get("curriculum_id"),
                        record.get("lesson_id"),
                        record["preset_id"],
                        json.dumps(record["parameters"], ensure_ascii=False),
                        json.dumps(record["result"], ensure_ascii=False),
                        record["created_at"],
                    ),
                )
        finally:
            conn.close()

    def list_lab_history(self, learner_id: str, *, limit: int = 20) -> list[dict[str, Any]]:
        cleaned = _clean_learner_id(learner_id)
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM learner_lab_experiments WHERE learner_id = ? ORDER BY created_at DESC LIMIT ?",
                (cleaned, max(1, int(limit))),
            ).fetchall()
            return [
                {
                    "experiment_id": str(r["experiment_id"]),
                    "learner_id": str(r["learner_id"]),
                    "curriculum_id": r["curriculum_id"],
                    "lesson_id": r["lesson_id"],
                    "preset_id": str(r["preset_id"]),
                    "parameters": json.loads(str(r["parameters_json"])),
                    "result": json.loads(str(r["result_json"])),
                    "created_at": str(r["created_at"]),
                }
                for r in rows
            ]
        finally:
            conn.close()

    # --- Safe Audit Log (Zero Secrets) ---

    def log_api_event(
        self,
        *,
        learner_id: Optional[str],
        method: str,
        path: str,
        status_code: int,
        latency_ms: float,
    ) -> None:
        now = _utc_now()
        lid_hash = hashlib.sha256(f"{learner_id}:{method}:{path}:{now}:{latency_ms}".encode("utf-8")).hexdigest()[:12]
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO api_audit_logs (log_id, learner_id, method, path, status_code, latency_ms, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (f"log_{lid_hash}", learner_id, method, path, int(status_code), round(float(latency_ms), 3), now),
                )
        finally:
            conn.close()


# ---------------------------------------------------------------------------
# Step 2: Foundational Knowledge Diagnosis (7 Prerequisite Domains)
# ---------------------------------------------------------------------------


DIAGNOSTIC_QUESTIONS: tuple[dict[str, Any], ...] = (
    {
        "question_id": "diag_q1_arithmetic_algebra",
        "domain_id": "arithmetic_algebra",
        "domain_label": "Arithmetic & Algebra",
        "prompt": "If z = w1*x1 + w2*x2 + b with w=(2, -1), x=(3, 4), and b=1, compute z and explain why affine shifts need a bias term b.",
        "expected_terms": ("3", "bias", "shift"),
        "alternative_numeric": "3",
        "gap_recommendation": "Review weighted linear combinations and bias offsets before studying single neurons.",
        "target_lesson_id": "lesson_01_linear_algebra_and_multivariable_calculus",
    },
    {
        "question_id": "diag_q2_functions_graphs",
        "domain_id": "functions_graphs",
        "domain_label": "Functions & Graphs",
        "prompt": "Why does composing only linear functions f(g(x)) = W2(W1 x) fail to bend a decision boundary on a graph unless a nonlinear activation is applied?",
        "expected_terms": ("linear", "nonlinear", "collapse"),
        "alternative_numeric": None,
        "gap_recommendation": "Practice composing nonlinear functions (sigmoid, tanh, ReLU) and sketching their graphs.",
        "target_lesson_id": "lesson_01_linear_algebra_and_multivariable_calculus",
    },
    {
        "question_id": "diag_q3_linear_algebra",
        "domain_id": "linear_algebra",
        "domain_label": "Linear Algebra",
        "prompt": "If W has shape (4, 3) and input vector x has shape (3, 1), what is the output shape of Wx, and is matrix multiplication commutative?",
        "expected_terms": ("4", "non-commutative"),
        "alternative_numeric": "not commutative",
        "gap_recommendation": "Reinforce matrix dimension alignment and transpose rules (A^T) for forward/backward passes.",
        "target_lesson_id": "lesson_01_linear_algebra_and_multivariable_calculus",
    },
    {
        "question_id": "diag_q4_calculus",
        "domain_id": "calculus",
        "domain_label": "Calculus & Chain Rule",
        "prompt": "Given L(u) and u = g(w), write the chain rule for dL/dw and state whether gradient descent steps along +dL/dw or -dL/dw to minimize loss.",
        "expected_terms": ("chain rule", "negative"),
        "alternative_numeric": "-dl/dw",
        "gap_recommendation": "Practice multivariable chain rule and directional derivatives before studying backpropagation.",
        "target_lesson_id": "lesson_01_linear_algebra_and_multivariable_calculus",
    },
    {
        "question_id": "diag_q5_probability_statistics",
        "domain_id": "probability_statistics",
        "domain_label": "Probability & Statistics",
        "prompt": "What property must softmax output probabilities satisfy across classes, and why does high variance or cross-entropy relate to uncertainty?",
        "expected_terms": ("sum to 1", "probability"),
        "alternative_numeric": "non-negative",
        "gap_recommendation": "Review probability distributions, expectation E[X], and cross-entropy loss intuition.",
        "target_lesson_id": "lesson_04_boltzmann_machines_and_stochastic_ representations",
    },
    {
        "question_id": "diag_q6_python_programming",
        "domain_id": "python_programming",
        "domain_label": "Python & Numerical Computing",
        "prompt": "How do vectorized NumPy/tensor operations differ from nested Python loops when computing dot products and gradient checks?",
        "expected_terms": ("vectorized", "finite difference"),
        "alternative_numeric": "numpy",
        "gap_recommendation": "Review vectorized array operations and numerical finite-difference gradient verification in Python.",
        "target_lesson_id": "lesson_01_linear_algebra_and_multivariable_calculus",
    },
    {
        "question_id": "diag_q7_basic_ml",
        "domain_id": "basic_ml",
        "domain_label": "Basic Machine Learning",
        "prompt": "How do you distinguish training loss vs validation loss to detect overfitting, and why hold out a test set?",
        "expected_terms": ("validation", "overfitting"),
        "alternative_numeric": "generalization",
        "gap_recommendation": "Study train/validation/test splits, generalization error, and regularization foundations.",
        "target_lesson_id": "lesson_03_generalization_and_dropout_regularization",
    },
)


class KnowledgeDiagnosticService:
    """Evaluates learner readiness across the 7 foundational AI/math domains."""

    def __init__(self, state_store: ProductStateStore) -> None:
        self.state_store = state_store

    def start_diagnostic(
        self,
        *,
        learner_id: str,
        goal_id: Optional[str] = None,
        curriculum_id: Optional[str] = None,
    ) -> dict[str, Any]:
        cleaned_learner = _clean_learner_id(learner_id)
        self.state_store.get_or_create_profile(cleaned_learner)
        now = _utc_now()
        dhash = hashlib.sha256(f"{cleaned_learner}:{goal_id}:{now}".encode("utf-8")).hexdigest()[:12]
        diagnostic_id = f"diag_{dhash}"
        payload = {
            "diagnostic_id": diagnostic_id,
            "learner_id": cleaned_learner,
            "goal_id": goal_id,
            "curriculum_id": curriculum_id,
            "questions": [
                {
                    "question_id": q["question_id"],
                    "domain_id": q["domain_id"],
                    "domain_label": q["domain_label"],
                    "prompt": q["prompt"],
                    "target_lesson_id": q["target_lesson_id"],
                }
                for q in DIAGNOSTIC_QUESTIONS
            ],
            "responses": {},
            "domain_scores": {},
            "identified_gaps": [],
            "recommended_start_lesson_id": "lesson_01_linear_algebra_and_multivariable_calculus",
            "recommended_depth": ExplanationDepth.BEGINNER.value,
            "summary_text": "Diagnostic started. Submit responses across the 7 foundational domains.",
            "status": "IN_PROGRESS",
            "created_at": now,
            "completed_at": None,
        }
        self.state_store.save_diagnostic(payload)
        return payload

    def submit_diagnostic(
        self,
        *,
        diagnostic_id: str,
        responses: Mapping[str, Any],
        acting_learner_id: Optional[str] = None,
    ) -> dict[str, Any]:
        existing = self.state_store.get_diagnostic(diagnostic_id)
        if existing is None:
            raise PlatformValidationError(
                "DIAGNOSTIC_NOT_FOUND",
                f"Diagnostic session '{diagnostic_id}' was not found.",
                {"diagnostic_id": diagnostic_id},
            )
        assert_learner_ownership(
            target_learner_id=existing["learner_id"],
            acting_learner_id=acting_learner_id,
            resource_type="diagnostic session",
        )
        if not isinstance(responses, Mapping) or not responses:
            raise PlatformValidationError(
                "INVALID_DIAGNOSTIC_RESPONSES",
                "responses must be a non-empty mapping of question_id -> answer string.",
            )

        domain_scores: dict[str, dict[str, Any]] = {}
        identified_gaps: list[dict[str, Any]] = []
        total_score = 0.0
        cleaned_responses: dict[str, str] = {}

        for q in DIAGNOSTIC_QUESTIONS:
            qid = q["question_id"]
            ans = str(responses.get(qid) or "").strip()
            cleaned_responses[qid] = ans
            ans_low = ans.lower()
            matched: list[str] = []
            for term in q["expected_terms"]:
                if term in ans_low:
                    matched.append(term)
            alt = q.get("alternative_numeric")
            if alt and alt in ans_low and alt not in matched:
                matched.append(alt)

            # Check for explicit negative confusion on calculus gradient or commutativity
            has_confusion = (
                (qid == "diag_q3_linear_algebra" and "always commutative" in ans_low)
                or (qid == "diag_q4_calculus" and ("+dl/dw" in ans_low or "positive gradient" in ans_low) and "not" not in ans_low)
            )
            if has_confusion:
                score = 0.2
                band = "GAP"
            elif len(ans.split()) >= 5 and len(matched) >= 2:
                score = 1.0
                band = "MASTERED"
            elif len(matched) >= 1 and len(ans) >= 8:
                score = 0.6
                band = "DEVELOPING"
            else:
                score = 0.1 if ans else 0.0
                band = "GAP"

            total_score += score
            domain_scores[q["domain_id"]] = {
                "domain_label": q["domain_label"],
                "score": round(score, 2),
                "status": band,
                "matched_indicators": matched,
            }
            if band != "MASTERED":
                identified_gaps.append(
                    {
                        "domain_id": q["domain_id"],
                        "domain_label": q["domain_label"],
                        "severity": "HIGH" if band == "GAP" else "MODERATE",
                        "recommendation": q["gap_recommendation"],
                        "target_lesson_id": q["target_lesson_id"],
                    }
                )

        avg_score = round(total_score / len(DIAGNOSTIC_QUESTIONS), 4)
        foundation_gaps = [
            g for g in identified_gaps
            if g["domain_id"] in {"arithmetic_algebra", "functions_graphs", "linear_algebra", "calculus"}
        ]
        if avg_score >= 0.85 and not foundation_gaps:
            rec_depth = ExplanationDepth.INTERMEDIATE.value
            rec_lesson = "lesson_02_backpropagation_and_automatic_differentiation"
            summary = (
                f"Diagnostic average {avg_score:.0%}: foundational mathematics and Python prerequisites are strong. "
                "Recommended starting point: Backpropagation & Reverse-Mode Automatic Differentiation at Intermediate depth."
            )
        elif avg_score >= 0.50:
            rec_depth = ExplanationDepth.BEGINNER.value
            rec_lesson = "lesson_01_linear_algebra_and_multivariable_calculus"
            gap_names = ", ".join(g["domain_label"] for g in identified_gaps[:3]) or "foundational concepts"
            summary = (
                f"Diagnostic average {avg_score:.0%}: solid partial foundation, with targeted gaps in {gap_names}. "
                "Begin with Lesson 1 (Linear Algebra & Multivariable Calculus) at Beginner depth before advancing to Backpropagation."
            )
        else:
            rec_depth = ExplanationDepth.FOUNDATIONAL_INTUITION.value
            rec_lesson = "lesson_01_linear_algebra_and_multivariable_calculus"
            summary = (
                f"Diagnostic average {avg_score:.0%}: foundational prerequisites need structured warm-up across arithmetic, graphs, "
                "linear algebra, and chain-rule calculus. Start at Foundational Intuition depth in Lesson 1 and use the Learning Lab."
            )

        updated = {
            **existing,
            "responses": cleaned_responses,
            "domain_scores": domain_scores,
            "identified_gaps": identified_gaps,
            "recommended_start_lesson_id": rec_lesson,
            "recommended_depth": rec_depth,
            "overall_score": avg_score,
            "summary_text": summary,
            "status": "COMPLETED",
            "completed_at": _utc_now(),
        }
        self.state_store.save_diagnostic(updated)
        return updated


# ---------------------------------------------------------------------------
# Step 5: Multi-Perspective Mathematical Learning & Educational Visuals
# ---------------------------------------------------------------------------


def get_lesson_mathematical_perspectives(lesson_id: str, concept_id: str) -> dict[str, Any]:
    """Return multi-perspective mathematical formulations + functional SVG diagram metadata."""
    perspectives: list[dict[str, str]] = [
        {
            "perspective": "Arithmetic & Scalar Evaluation",
            "formulation": "Evaluate y_hat = w1*x1 + w2*x2 + b step by step with concrete numbers before generalizing to N inputs.",
            "insight": "Concrete numerical plugging exposes sign errors, scale explosions, and bias shifts immediately.",
        },
        {
            "perspective": "Geometry & Vector Spaces",
            "formulation": "A weight vector w defines a hyperplane w^T x + b = 0 partitioning input space into half-spaces; cosine similarity measures alignment.",
            "insight": "Matrix multiplication Wx rotates, scales, and projects vectors into higher- or lower-dimensional subspaces.",
        },
        {
            "perspective": "Algebra & Functions",
            "formulation": "Composition h = sigma(W2 * phi(W1 x + b1) + b2) maps Euclidean domain R^d -> representation R^h -> predictions.",
            "insight": "Nonlinearity phi prevents collapsing L linear layers into one matrix product W_eff * x.",
        },
        {
            "perspective": "Graphs & Computational DAGs",
            "formulation": "Nodes denote intermediate tensors (z, a, L) and edges carry local Jacobians for topological forward and reverse passes.",
            "insight": "A computational graph makes parameter sharing and residual skip connections explicit as parallel paths.",
        },
        {
            "perspective": "Calculus & Gradients",
            "formulation": "nabla_w L points along steepest ascent; gradient descent updates w <- w - eta * (dL/dz * dz/dw).",
            "insight": "Reverse-mode differentiation reuses cached forward activations a^(l-1) in a single O(W) backward pass.",
        },
        {
            "perspective": "Probability & Statistics",
            "formulation": "Softmax normalizes logits to P(y|x); cross-entropy loss L = -sum y_k log p_k measures distributional divergence.",
            "insight": "Weight regularization and dropout reduce estimator variance across finite noisy datasets.",
        },
    ]

    if "backprop" in concept_id or "lesson_02" in lesson_id:
        svg_diagram = _render_backprop_graph_svg()
        worked = {
            "title": "Two-Step Chain Rule Verification",
            "inputs": "x = 2.0, w1 = 0.5, w2 = -1.5, target y = 1.0",
            "forward": "z1 = w1*x = 1.0 -> h = tanh(1.0) = 0.7616 -> y_hat = w2*h = -1.1424 -> L = 0.5*(y_hat - y)^2 = 2.2950",
            "backward": "dL/dy_hat = -2.1424 -> dL/dw2 = dL/dy_hat * h = -1.6317 -> dL/dh = dL/dy_hat * w2 = 3.2136 -> dL/dw1 = dL/dh * (1 - h^2) * x = 2.6992",
        }
    elif "transformer" in concept_id or "attention" in concept_id:
        svg_diagram = _render_attention_flow_svg()
        worked = {
            "title": "Scaled Dot-Product Variance Normalization",
            "inputs": "d_k = 64, unscaled q^T k variance = 64 -> std = 8.0",
            "forward": "Scale scores by 1/sqrt(64) = 1/8 before softmax(QK^T / sqrt(d_k))V",
            "backward": "Softmax Jacobian stays in high-gradient linear regime rather than saturating to ~0.",
        }
    else:
        svg_diagram = _render_neuron_activation_svg()
        worked = {
            "title": "Linear Transformation + Activation Sensitivity",
            "inputs": "W = [[1.0, -0.5], [0.5, 2.0]], x = [2.0, -1.0], b = [0.2, 0.1]",
            "forward": "z = Wx + b = [2.7, -0.9]; a = tanh(z) = [0.9910, -0.7163]",
            "backward": "da/dz = 1 - tanh(z)^2 = [0.0179, 0.4869] (notice saturation when |z| > 2.5).",
        }

    return {
        "lesson_id": lesson_id,
        "concept_id": concept_id,
        "perspectives": perspectives,
        "worked_numerical_example": worked,
        "svg_diagram": svg_diagram,
        "recommended_lab_preset": (
            "chain_rule_backprop_stepper"
            if "backprop" in concept_id or "lesson_02" in lesson_id
            else ("gradient_descent_dynamics" if "residual" in concept_id else "neuron_weighted_sum")
        ),
    }


def _render_neuron_activation_svg() -> str:
    return (
        '<svg viewBox="0 0 460 150" width="100%" height="150" role="img" aria-label="Single neuron weighted sum and nonlinear activation graph">'
        '<rect x="4" y="4" width="452" height="142" rx="8" fill="none" stroke="currentColor" stroke-opacity="0.25"/>'
        '<circle cx="52" cy="44" r="18" fill="none" stroke="currentColor" stroke-width="1.8"/><text x="52" y="48" text-anchor="middle" font-size="12" fill="currentColor">x1</text>'
        '<circle cx="52" cy="106" r="18" fill="none" stroke="currentColor" stroke-width="1.8"/><text x="52" y="110" text-anchor="middle" font-size="12" fill="currentColor">x2</text>'
        '<line x1="70" y1="44" x2="178" y2="75" stroke="#C84B31" stroke-width="2"/><text x="120" y="46" font-size="11" fill="currentColor">w1</text>'
        '<line x1="70" y1="106" x2="178" y2="75" stroke="#C84B31" stroke-width="2"/><text x="120" y="106" font-size="11" fill="currentColor">w2</text>'
        '<circle cx="204" cy="75" r="26" fill="none" stroke="#C84B31" stroke-width="2"/><text x="204" y="79" text-anchor="middle" font-size="12" fill="currentColor">z=w·x+b</text>'
        '<line x1="230" y1="75" x2="296" y2="75" stroke="#1E6F5C" stroke-width="2"/>'
        '<rect x="296" y="51" width="70" height="48" rx="6" fill="none" stroke="#1E6F5C" stroke-width="2"/><text x="331" y="79" text-anchor="middle" font-size="12" fill="currentColor">sigma(z)</text>'
        '<line x1="366" y1="75" x2="412" y2="75" stroke="#1E6F5C" stroke-width="2"/><text x="424" y="79" font-size="12" fill="currentColor">a</text>'
        '</svg>'
    )


def _render_backprop_graph_svg() -> str:
    return (
        '<svg viewBox="0 0 460 150" width="100%" height="150" role="img" aria-label="Forward activation and backward gradient computational graph">'
        '<rect x="4" y="4" width="452" height="142" rx="8" fill="none" stroke="currentColor" stroke-opacity="0.25"/>'
        '<rect x="20" y="34" width="76" height="36" rx="6" fill="none" stroke="#1E6F5C" stroke-width="1.8"/><text x="58" y="56" text-anchor="middle" font-size="11" fill="currentColor">z1 = w1*x</text>'
        '<rect x="132" y="34" width="76" height="36" rx="6" fill="none" stroke="#1E6F5C" stroke-width="1.8"/><text x="170" y="56" text-anchor="middle" font-size="11" fill="currentColor">h = tanh(z1)</text>'
        '<rect x="244" y="34" width="80" height="36" rx="6" fill="none" stroke="#1E6F5C" stroke-width="1.8"/><text x="284" y="56" text-anchor="middle" font-size="11" fill="currentColor">y_hat = w2*h</text>'
        '<rect x="360" y="34" width="80" height="36" rx="6" fill="none" stroke="#C84B31" stroke-width="2"/><text x="400" y="56" text-anchor="middle" font-size="11" fill="currentColor">Loss L</text>'
        '<line x1="96" y1="52" x2="132" y2="52" stroke="#1E6F5C" stroke-width="2"/>'
        '<line x1="208" y1="52" x2="244" y2="52" stroke="#1E6F5C" stroke-width="2"/>'
        '<line x1="324" y1="52" x2="360" y2="52" stroke="#1E6F5C" stroke-width="2"/>'
        '<path d="M 380 84 L 80 84" stroke="#C84B31" stroke-width="2" stroke-dasharray="4 3"/>'
        '<text x="230" y="106" text-anchor="middle" font-size="11" fill="#C84B31">Backward chain rule: dL/dw1 = (dL/dy_hat) * w2 * (1 - h^2) * x</text>'
        '<text x="230" y="126" text-anchor="middle" font-size="10" fill="currentColor">Forward pass caches h; reverse pass propagates sensitivity in O(W)</text>'
        '</svg>'
    )


def _render_attention_flow_svg() -> str:
    return (
        '<svg viewBox="0 0 460 150" width="100%" height="150" role="img" aria-label="Scaled dot-product attention Q K V computation">'
        '<rect x="4" y="4" width="452" height="142" rx="8" fill="none" stroke="currentColor" stroke-opacity="0.25"/>'
        '<rect x="24" y="32" width="76" height="34" rx="6" fill="none" stroke="currentColor" stroke-width="1.8"/><text x="62" y="53" text-anchor="middle" font-size="11" fill="currentColor">Q · K^T</text>'
        '<rect x="132" y="32" width="90" height="34" rx="6" fill="none" stroke="#C84B31" stroke-width="2"/><text x="177" y="53" text-anchor="middle" font-size="11" fill="currentColor">/ sqrt(d_k)</text>'
        '<rect x="254" y="32" width="84" height="34" rx="6" fill="none" stroke="#1E6F5C" stroke-width="2"/><text x="296" y="53" text-anchor="middle" font-size="11" fill="currentColor">softmax</text>'
        '<rect x="368" y="32" width="72" height="34" rx="6" fill="none" stroke="#1E6F5C" stroke-width="2"/><text x="404" y="53" text-anchor="middle" font-size="11" fill="currentColor">x V</text>'
        '<line x1="100" y1="49" x2="132" y2="49" stroke="currentColor" stroke-width="2"/>'
        '<line x1="222" y1="49" x2="254" y2="49" stroke="currentColor" stroke-width="2"/>'
        '<line x1="338" y1="49" x2="368" y2="49" stroke="#1E6F5C" stroke-width="2"/>'
        '<text x="230" y="106" text-anchor="middle" font-size="11" fill="currentColor">Scaling prevents high-variance dot products from saturating softmax gradients</text>'
        '</svg>'
    )


# ---------------------------------------------------------------------------
# Step 6: Safe Controlled Mathematical & Neural Learning Lab
# ---------------------------------------------------------------------------


LAB_PRESETS: tuple[dict[str, Any], ...] = (
    {
        "preset_id": "neuron_weighted_sum",
        "title": "Single Neuron & Activation Explorer",
        "description": "Adjust weights w1, w2, bias b, and activation (sigmoid, tanh, relu) to observe pre-activation z, output a, and local derivative sigma'(z).",
        "default_parameters": {
            "x1": 1.2,
            "x2": -0.8,
            "w1": 1.5,
            "w2": 0.9,
            "b": -0.3,
            "activation": "sigmoid",
        },
    },
    {
        "preset_id": "forward_loss_explorer",
        "title": "Forward Pass & Loss Surface Sweep",
        "description": "Observe how sweeping weight w across [-3, 3] changes predicted output a = sigma(w*x + b), squared error MSE, and binary cross-entropy loss.",
        "default_parameters": {
            "x": 1.5,
            "w": 0.8,
            "b": 0.1,
            "y_target": 1.0,
            "activation": "sigmoid",
        },
    },
    {
        "preset_id": "gradient_descent_dynamics",
        "title": "Gradient Descent & Learning Rate Dynamics",
        "description": "Simulate bounded gradient descent on L(w) = 0.5 * (sigma(w*x) - y)^2 or quadratic loss. Observe smooth convergence vs oscillation/overshoot when eta is too large.",
        "default_parameters": {
            "x": 1.5,
            "y_target": 0.9,
            "w_init": -1.5,
            "learning_rate": 0.4,
            "steps": 25,
            "surface": "quadratic",
        },
    },
    {
        "preset_id": "chain_rule_backprop_stepper",
        "title": "Chain Rule & Reverse-Mode Backpropagation Stepper",
        "description": "Trace cached activations and reverse-mode derivatives across a 2-weight graph (w1 -> tanh -> w2 -> MSE) and verify against finite-difference gradients.",
        "default_parameters": {
            "x": 2.0,
            "w1": 0.5,
            "w2": -1.5,
            "y_target": 1.0,
        },
    },
)


def _activation_val_and_deriv(z: float, activation: str) -> tuple[float, float]:
    act = str(activation or "sigmoid").strip().lower()
    if act == "sigmoid":
        clamped = max(-30.0, min(30.0, z))
        a = 1.0 / (1.0 + math.exp(-clamped))
        return a, a * (1.0 - a)
    if act == "tanh":
        a = math.tanh(max(-20.0, min(20.0, z)))
        return a, 1.0 - (a * a)
    if act == "relu":
        a = max(0.0, z)
        return a, 1.0 if z > 0.0 else 0.0
    raise PlatformValidationError(
        "INVALID_LAB_PARAMETER",
        f"Unsupported activation {activation!r}; expected 'sigmoid', 'tanh', or 'relu'.",
    )


def _bounded_float(params: Mapping[str, Any], key: str, default: float, *, low: float = -100.0, high: float = 100.0) -> float:
    raw = params.get(key, default)
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise PlatformValidationError("INVALID_LAB_PARAMETER", f"Parameter '{key}' must be numeric.") from exc
    if not math.isfinite(val) or val < low or val > high:
        raise PlatformValidationError("INVALID_LAB_PARAMETER", f"Parameter '{key}' must be in [{low}, {high}].")
    return val


class LearningLabService:
    """Safe, pure-Python interactive mathematical & neural experiment runner (no eval/exec)."""

    def __init__(self, state_store: ProductStateStore) -> None:
        self.state_store = state_store

    def list_presets(self) -> list[dict[str, Any]]:
        return [dict(p) for p in LAB_PRESETS]

    def run_experiment(
        self,
        *,
        learner_id: str,
        preset_id: str,
        parameters: Optional[Mapping[str, Any]] = None,
        curriculum_id: Optional[str] = None,
        lesson_id: Optional[str] = None,
        persist: bool = True,
    ) -> dict[str, Any]:
        cleaned_learner = _clean_learner_id(learner_id)
        params = dict(parameters or {})
        pid = str(preset_id or "").strip()

        if pid == "neuron_weighted_sum":
            x1 = _bounded_float(params, "x1", 1.2)
            x2 = _bounded_float(params, "x2", -0.8)
            w1 = _bounded_float(params, "w1", 1.5)
            w2 = _bounded_float(params, "w2", 0.9)
            b = _bounded_float(params, "b", -0.3)
            act = str(params.get("activation", "sigmoid")).lower()
            z = w1 * x1 + w2 * x2 + b
            a, da_dz = _activation_val_and_deriv(z, act)
            norm_params = {"x1": x1, "x2": x2, "w1": w1, "w2": w2, "b": b, "activation": act}
            sweep = []
            for idx in range(13):
                zs = -3.0 + idx * 0.5
                av, dv = _activation_val_and_deriv(zs, act)
                sweep.append({"z": round(zs, 2), "activation": round(av, 4), "derivative": round(dv, 4)})
            result: dict[str, Any] = {
                "preset_id": pid,
                "z_weighted_sum": round(z, 6),
                "output_activation": round(a, 6),
                "local_derivative_da_dz": round(da_dz, 6),
                "arithmetic_trace": f"z = ({w1:.3f}*{x1:.3f}) + ({w2:.3f}*{x2:.3f}) + ({b:.3f}) = {z:.4f}; {act}({z:.4f}) = {a:.4f}",
                "geometric_interpretation": f"Point x=({x1:.2f}, {x2:.2f}) lies at signed distance proportional to z={z:.3f} from boundary {w1:.2f}*x1 + {w2:.2f}*x2 + {b:.2f} = 0.",
                "plot_series": sweep,
                "observation": "Notice derivative da/dz shrinks toward 0 when |z| is large for sigmoid/tanh (saturation).",
            }

        elif pid == "forward_loss_explorer":
            x = _bounded_float(params, "x", 1.5)
            w = _bounded_float(params, "w", 0.8)
            b = _bounded_float(params, "b", 0.1)
            y_target = _bounded_float(params, "y_target", 1.0, low=0.0, high=1.0)
            act = str(params.get("activation", "sigmoid")).lower()
            z = w * x + b
            y_hat, da_dz = _activation_val_and_deriv(z, act)
            mse = 0.5 * ((y_hat - y_target) ** 2)
            eps = 1e-7
            y_prob = max(eps, min(1.0 - eps, y_hat if act == "sigmoid" else 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, z))))))
            bce = -(y_target * math.log(y_prob) + (1.0 - y_target) * math.log(1.0 - y_prob))
            norm_params = {"x": x, "w": w, "b": b, "y_target": y_target, "activation": act}
            sweep = []
            for idx in range(13):
                ws = -3.0 + idx * 0.5
                zs = ws * x + b
                yh, _ = _activation_val_and_deriv(zs, act)
                sweep.append({"w": round(ws, 2), "y_hat": round(yh, 4), "mse_loss": round(0.5 * ((yh - y_target) ** 2), 4)})
            result = {
                "preset_id": pid,
                "z": round(z, 6),
                "y_hat": round(y_hat, 6),
                "mse_loss": round(mse, 6),
                "bce_loss": round(bce, 6),
                "dL_mse_dw": round((y_hat - y_target) * da_dz * x, 6),
                "plot_series": sweep,
                "observation": f"At w={w:.2f}, prediction y_hat={y_hat:.4f} vs target {y_target:.2f} yields MSE={mse:.4f}.",
            }

        elif pid == "gradient_descent_dynamics":
            x = _bounded_float(params, "x", 1.5, low=-10.0, high=10.0)
            y_target = _bounded_float(params, "y_target", 0.9, low=-10.0, high=10.0)
            w = _bounded_float(params, "w_init", -1.5, low=-10.0, high=10.0)
            lr = _bounded_float(params, "learning_rate", 0.4, low=0.0001, high=5.0)
            steps = int(_bounded_float(params, "steps", 25, low=1, high=200))
            surface = str(params.get("surface", "quadratic")).lower()
            if surface not in ("quadratic", "sigmoid_mse"):
                raise PlatformValidationError("INVALID_LAB_PARAMETER", "surface must be 'quadratic' or 'sigmoid_mse'.")
            norm_params = {"x": x, "y_target": y_target, "w_init": w, "learning_rate": lr, "steps": steps, "surface": surface}
            trajectory: list[dict[str, float]] = []
            diverged = False
            for step_idx in range(steps + 1):
                if surface == "quadratic":
                    pred = w * x
                    loss = 0.5 * ((pred - y_target) ** 2)
                    grad = (pred - y_target) * x
                else:
                    pred, deriv = _activation_val_and_deriv(w * x, "sigmoid")
                    loss = 0.5 * ((pred - y_target) ** 2)
                    grad = (pred - y_target) * deriv * x
                trajectory.append(
                    {
                        "step": float(step_idx),
                        "w": round(w, 6),
                        "loss": round(min(loss, 1e6), 6),
                        "grad": round(max(-1e6, min(1e6, grad)), 6),
                    }
                )
                if loss > 1e5 or abs(w) > 1e4:
                    diverged = True
                    break
                w = w - lr * grad

            first_loss = trajectory[0]["loss"]
            final_loss = trajectory[-1]["loss"]
            if diverged or final_loss > first_loss * 1.1:
                regime = "DIVERGING_OR_OSCILLATING_LR_TOO_HIGH"
            elif final_loss < first_loss * 0.15:
                regime = "CONVERGING_SMOOTHLY"
            else:
                regime = "CONVERGING_SLOWLY"
            result = {
                "preset_id": pid,
                "regime": regime,
                "initial_loss": first_loss,
                "final_loss": final_loss,
                "final_w": trajectory[-1]["w"],
                "steps_executed": len(trajectory) - 1,
                "trajectory": trajectory,
                "observation": (
                    f"Gradient descent regime={regime}: loss moved from {first_loss:.4f} to {final_loss:.4f} over {len(trajectory)-1} steps at learning_rate={lr}."
                ),
            }

        elif pid == "chain_rule_backprop_stepper":
            x = _bounded_float(params, "x", 2.0)
            w1 = _bounded_float(params, "w1", 0.5)
            w2 = _bounded_float(params, "w2", -1.5)
            y_target = _bounded_float(params, "y_target", 1.0)
            norm_params = {"x": x, "w1": w1, "w2": w2, "y_target": y_target}

            def _loss_fn(tw1: float, tw2: float) -> float:
                tz1 = tw1 * x
                th = math.tanh(max(-20.0, min(20.0, tz1)))
                ty = tw2 * th
                return 0.5 * ((ty - y_target) ** 2)

            z1 = w1 * x
            h = math.tanh(max(-20.0, min(20.0, z1)))
            y_hat = w2 * h
            loss = 0.5 * ((y_hat - y_target) ** 2)

            # Reverse-mode analytical pass
            dL_dy = y_hat - y_target
            dL_dw2 = dL_dy * h
            dL_dh = dL_dy * w2
            dh_dz1 = 1.0 - (h * h)
            dL_dw1 = dL_dh * dh_dz1 * x

            # Finite-difference numerical verification
            eps = 1e-6
            num_dw1 = (_loss_fn(w1 + eps, w2) - _loss_fn(w1 - eps, w2)) / (2.0 * eps)
            num_dw2 = (_loss_fn(w1, w2 + eps) - _loss_fn(w1, w2 - eps)) / (2.0 * eps)
            max_err = max(abs(dL_dw1 - num_dw1), abs(dL_dw2 - num_dw2))
            result = {
                "preset_id": pid,
                "forward_cache": {"x": x, "z1": round(z1, 6), "h": round(h, 6), "y_hat": round(y_hat, 6), "loss": round(loss, 6)},
                "analytical_gradients": {
                    "dL_dy_hat": round(dL_dy, 6),
                    "dL_dw2": round(dL_dw2, 6),
                    "dL_dh": round(dL_dh, 6),
                    "dh_dz1": round(dh_dz1, 6),
                    "dL_dw1": round(dL_dw1, 6),
                },
                "numerical_gradient_check": {
                    "finite_diff_dL_dw1": round(num_dw1, 6),
                    "finite_diff_dL_dw2": round(num_dw2, 6),
                    "max_abs_error": float(f"{max_err:.3e}"),
                    "passed": max_err < 1e-5,
                },
                "observation": "Analytical reverse-mode gradients match central finite-difference verification within 1e-5.",
            }

        else:
            raise PlatformValidationError(
                "UNKNOWN_LAB_PRESET",
                f"Unknown learning lab preset {preset_id!r}.",
                {"valid_presets": [p["preset_id"] for p in LAB_PRESETS]},
            )

        now = _utc_now()
        exp_hash = hashlib.sha256(f"{cleaned_learner}:{pid}:{now}:{json.dumps(norm_params, sort_keys=True)}".encode("utf-8")).hexdigest()[:12]
        record = {
            "experiment_id": f"exp_{exp_hash}",
            "learner_id": cleaned_learner,
            "curriculum_id": curriculum_id,
            "lesson_id": lesson_id,
            "preset_id": pid,
            "parameters": norm_params,
            "result": result,
            "created_at": now,
        }
        if persist:
            self.state_store.save_lab_experiment(record)
        return record


# ---------------------------------------------------------------------------
# Operations: SQLite Backup & Verification
# ---------------------------------------------------------------------------


def create_sqlite_backup(source_db: Path | str, destination_db: Path | str) -> dict[str, Any]:
    """Create a consistent SQLite backup using SQLite's online backup API and verify integrity."""
    src_path = Path(source_db).resolve()
    dst_path = Path(destination_db).resolve()
    if not src_path.is_file():
        raise FileNotFoundError(f"Source SQLite database not found: {src_path}")
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    src_conn = sqlite3.connect(f"file:{src_path}?mode=ro", uri=True)
    dst_conn = sqlite3.connect(str(dst_path))
    try:
        src_conn.backup(dst_conn)
        integrity = dst_conn.execute("PRAGMA integrity_check;").fetchone()
        integrity_status = str(integrity[0]) if integrity else "unknown"
    finally:
        dst_conn.close()
        src_conn.close()

    h = hashlib.sha256()
    with dst_path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return {
        "source_db": str(src_path),
        "backup_db": str(dst_path),
        "integrity_check": integrity_status,
        "backup_sha256": h.hexdigest(),
        "size_bytes": dst_path.stat().st_size,
        "created_at": _utc_now(),
    }
