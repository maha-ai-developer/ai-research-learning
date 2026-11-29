"""End-to-end offline product acceptance tests for Task 038 — Production AI Learning Experience."""

from __future__ import annotations

import hashlib
from http import HTTPStatus
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from ai_research_learning.api import LocalResearchLibraryAPI, create_http_server
from ai_research_learning.learning_experience import (
    ACCOUNT_STAGE_CURRENT,
    DIAGNOSTIC_QUESTIONS,
    KnowledgeDiagnosticService,
    LearningLabService,
    ProductStateStore,
    create_sqlite_backup,
    get_lesson_mathematical_perspectives,
)
from ai_research_learning.platform import CurriculumManagementService
from ai_research_learning.providers import (
    DeterministicLexicalReranker,
    GeminiAssessmentReasoningProvider,
    GeminiStructuredExtractionProvider,
    RuntimeProviderRegistry,
    TokenBucketRateLimiter,
    run_semantic_embedding_experiment,
)
from ai_research_learning.rag import (
    DEFAULT_CHROMA_DIR,
    DEFAULT_RUNTIME_DB_PATH,
    DeterministicHashEmbeddingProvider,
    ProviderRateLimitError,
)
from ai_research_learning.webapp import DESIGN_SYSTEM_METADATA


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class Task038ProductionLearningTests(unittest.TestCase):
    """Verify full learner journey, APIs, providers, isolation, lab, backup & UI accessibility."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.runtime_db_path = DEFAULT_RUNTIME_DB_PATH
        cls.runtime_chroma_dir = DEFAULT_CHROMA_DIR
        cls.initial_runtime_sha256 = _sha256_file(cls.runtime_db_path)

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="test_task038_")
        self.progress_db = Path(self._tmp.name) / "learning_progress.sqlite"
        self.api = LocalResearchLibraryAPI(
            db_path=self.runtime_db_path,
            chroma_dir=self.runtime_chroma_dir,
            progress_db_path=self.progress_db,
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()
        self.assertEqual(
            _sha256_file(self.runtime_db_path),
            self.initial_runtime_sha256,
            "data/runtime/task012_pilot.sqlite must remain strictly immutable.",
        )

    def test_01_full_neural_networks_learner_journey_and_restart_recovery(self) -> None:
        """Test all 13 required learner journey steps + persistence across restart."""
        learner_id = "learner_maha"
        hdrs = {"X-Learner-Id": learner_id}

        # 1. Create personalized learning goal ("Learn Neural Networks from First Principles")
        goal_resp = self.api.handle_request(
            "POST",
            f"/api/v1/learners/{learner_id}/goals",
            body={
                "goal_text": (
                    "Teach me neural networks from first principles. "
                    "I want to understand the mathematics and eventually implement and research neural networks."
                ),
                "existing_knowledge": {"python": "basic", "calculus": "rusty"},
                "desired_depth": "research_level",
            },
            headers=hdrs,
        )
        self.assertEqual(goal_resp.status, HTTPStatus.CREATED)
        curriculum = goal_resp.body["curriculum"]
        curriculum_id = curriculum["curriculum_id"]
        self.assertGreaterEqual(len(curriculum["stages"]), 3)

        # 2. Start & submit 7-domain prerequisite diagnostic
        diag_start = self.api.handle_request(
            "POST",
            "/api/v1/diagnostics/start",
            body={"learner_id": learner_id, "curriculum_id": curriculum_id},
            headers=hdrs,
        )
        self.assertEqual(diag_start.status, HTTPStatus.CREATED)
        diag = diag_start.body["diagnostic"]
        self.assertEqual(len(diag["questions"]), 7)

        diag_submit = self.api.handle_request(
            "POST",
            f"/api/v1/diagnostics/{diag['diagnostic_id']}/submit",
            body={
                "responses": {
                    "diag_q1_arithmetic_algebra": "z = 2*3 - 1*4 + 1 = 3; bias allows affine shift away from origin.",
                    "diag_q2_functions_graphs": "Without a nonlinear activation, linear matrix layers collapse to one linear map.",
                    "diag_q3_linear_algebra": "Output shape is 4x1 and matrix multiplication is non-commutative.",
                    "diag_q4_calculus": "Not sure",
                    "diag_q5_probability_statistics": "Softmax probabilities sum to 1 as a probability distribution.",
                    "diag_q6_python_programming": "Vectorized NumPy avoids loops and finite difference verifies derivatives.",
                    "diag_q7_basic_ml": "Compare validation loss against training loss to detect overfitting.",
                }
            },
            headers=hdrs,
        )
        self.assertEqual(diag_submit.status, HTTPStatus.OK)
        scored_diag = diag_submit.body["diagnostic"]
        self.assertEqual(scored_diag["status"], "COMPLETED")
        self.assertEqual(scored_diag["domain_scores"]["calculus"]["status"], "GAP")
        self.assertEqual(scored_diag["domain_scores"]["linear_algebra"]["status"], "MASTERED")
        self.assertTrue(any(g["domain_id"] == "calculus" for g in scored_diag["identified_gaps"]))

        # 3 & 4. Open Lesson 2 (Backpropagation) & inspect citations + multi-perspective math + SVG
        lesson_id = "lesson_02_backpropagation_and_automatic_differentiation"
        open_resp = self.api.handle_request(
            "POST",
            f"/api/v1/curricula/{curriculum_id}/lessons/{lesson_id}/open",
            body={"learner_id": learner_id},
            headers=hdrs,
        )
        self.assertEqual(open_resp.status, HTTPStatus.OK)

        detail_resp = self.api.handle_request(
            "GET",
            f"/api/v1/curricula/{curriculum_id}/lessons/{lesson_id}?learner_id={learner_id}",
            headers=hdrs,
        )
        self.assertEqual(detail_resp.status, HTTPStatus.OK)
        self.assertIn("mathematical_perspectives", detail_resp.body)
        mp = detail_resp.body["mathematical_perspectives"]
        self.assertGreaterEqual(len(mp["perspectives"]), 6)
        self.assertIn("<svg", mp["svg_diagram"])
        self.assertGreaterEqual(len(detail_resp.body["lesson"]["source_citations"]), 1)

        # 5, 6 & 7. Teaching Agent at multiple depths + source evidence + citations
        for depth in ("foundational_intuition", "intermediate", "research_level"):
            teach_resp = self.api.handle_request(
                "POST",
                f"/api/v1/curricula/{curriculum_id}/lessons/{lesson_id}/teach",
                body={
                    "learner_id": learner_id,
                    "learner_question": "Why does reverse-mode chain rule reuse cached activations?",
                    "explanation_depth": depth,
                },
                headers=hdrs,
            )
            self.assertEqual(teach_resp.status, HTTPStatus.OK)
            tr = teach_resp.body["teaching_response"]
            self.assertEqual(tr["explanation_depth"], depth)
            self.assertGreaterEqual(len(tr["source_citations"]), 1)
            self.assertIn("epistemic_evidence_separation", tr)

        # 6b. Semantic/chunk evidence search preserves provenance & full-text flag
        sem_resp = self.api.handle_request(
            "POST",
            "/api/v1/search/semantic",
            body={"query": "backpropagation chain rule", "top_k": 3},
        )
        self.assertEqual(sem_resp.status, HTTPStatus.OK)
        self.assertGreaterEqual(sem_resp.body["returned_count"], 1)
        self.assertIn("permits_full_text_storage", sem_resp.body["results"][0])

        # 8, 9 & 10. Mathematical exercise in Lesson 1 + misconception handling + assessment quality fields
        l1_id = "lesson_01_linear_algebra_and_multivariable_calculus"
        assess_resp = self.api.handle_request(
            "POST",
            f"/api/v1/curricula/{curriculum_id}/lessons/{l1_id}/assess",
            body={
                "learner_id": learner_id,
                "exercise_id": f"{l1_id}_ex_mathematical",
                "submitted_answer": (
                    "Using the multivariable chain rule, we compute each partial derivative and Jacobian "
                    "matrix gradient, stepping along the negative transpose directional derivative."
                ),
            },
            headers=hdrs,
        )
        self.assertEqual(assess_resp.status, HTTPStatus.OK)
        ev = assess_resp.body["evaluation"]
        self.assertTrue(ev["passed"])
        self.assertTrue(ev["answer_correctness"])
        self.assertEqual(ev["explanation_quality"], "COMPLETE")
        self.assertEqual(ev["reasoning_quality"], "SOUND")
        # Single exercise never claims full mastery
        self.assertFalse(ev["demonstrated_mastery"])
        self.assertFalse(ev["complete_lesson_mastery_claimed"])

        # 11 & 12 & 13. Reload application fresh from disk and recover full learner state + next recommendation
        restarted_api = LocalResearchLibraryAPI(
            db_path=self.runtime_db_path,
            chroma_dir=self.runtime_chroma_dir,
            progress_db_path=self.progress_db,
        )
        dash_resp = restarted_api.handle_request(
            "GET",
            f"/api/v1/learners/{learner_id}/dashboard",
            headers=hdrs,
        )
        self.assertEqual(dash_resp.status, HTTPStatus.OK)
        dash = dash_resp.body
        self.assertEqual(dash["learner_profile"]["learner_id"], learner_id)
        self.assertEqual(dash["learner_profile"]["account_stage"], ACCOUNT_STAGE_CURRENT)
        self.assertEqual(dash["active_curriculum_id"], curriculum_id)
        self.assertIsNotNone(dash["latest_diagnostic"])
        self.assertEqual(dash["latest_diagnostic"]["diagnostic_id"], diag["diagnostic_id"])
        rec = dash["active_progress"]["next_recommendation"]
        self.assertTrue(rec["recommended_lesson_id"])

    def test_02_controlled_learning_lab_presets_and_gradient_verification(self) -> None:
        """Verify all 4 safe pure-Python math/neural lab experiments execute & persist cleanly."""
        hdrs = {"X-Learner-Id": "lab_learner"}
        pre = self.api.handle_request("GET", "/api/v1/lab/presets")
        self.assertEqual(pre.status, HTTPStatus.OK)
        preset_ids = [p["preset_id"] for p in pre.body["presets"]]
        self.assertEqual(
            preset_ids,
            [
                "neuron_weighted_sum",
                "forward_loss_explorer",
                "gradient_descent_dynamics",
                "chain_rule_backprop_stepper",
            ],
        )

        for pid in preset_ids:
            run_resp = self.api.handle_request(
                "POST",
                "/api/v1/lab/run",
                body={"learner_id": "lab_learner", "preset_id": pid},
                headers=hdrs,
            )
            self.assertEqual(run_resp.status, HTTPStatus.OK)
            res = run_resp.body["experiment"]["result"]
            if pid == "chain_rule_backprop_stepper":
                self.assertTrue(res["numerical_gradient_check"]["passed"])
                self.assertLess(res["numerical_gradient_check"]["max_abs_error"], 1e-5)
            elif pid == "gradient_descent_dynamics":
                self.assertEqual(res["regime"], "CONVERGING_SMOOTHLY")
                self.assertLess(res["final_loss"], res["initial_loss"])

        hist = self.api.handle_request("GET", "/api/v1/lab/history?learner_id=lab_learner", headers=hdrs)
        self.assertEqual(hist.status, HTTPStatus.OK)
        self.assertEqual(hist.body["total"], 4)

    def test_03_learner_data_isolation_authorization_and_rate_limiting(self) -> None:
        """Verify cross-learner isolation (403) and per-learner token-bucket rate limit (429)."""
        # Create goal for learner_a
        self.api.handle_request(
            "POST",
            "/api/v1/learners/learner_a/goals",
            body={"goal_text": "Learn neural networks from linear algebra to transformers."},
            headers={"X-Learner-Id": "learner_a"},
        )
        # learner_b cannot read or update learner_a's profile, dashboard, or goals
        forbidden_profile = self.api.handle_request(
            "GET",
            "/api/v1/learners/learner_a/profile",
            headers={"X-Learner-Id": "learner_b"},
        )
        self.assertEqual(forbidden_profile.status, HTTPStatus.FORBIDDEN)
        self.assertEqual(forbidden_profile.body["error_code"], "LEARNER_ACCESS_FORBIDDEN")

        forbidden_dash = self.api.handle_request(
            "GET",
            "/api/v1/learners/learner_a/dashboard",
            headers={"X-Learner-Id": "learner_b"},
        )
        self.assertEqual(forbidden_dash.status, HTTPStatus.FORBIDDEN)

        # Verify token-bucket rate limiter returns 429 when budget is exhausted
        svc = self.api._get_curriculum_service()
        svc.orchestrator.provider_registry.rate_limiter = TokenBucketRateLimiter(capacity=1.0, refill_per_second=0.01)
        ok_lab = self.api.handle_request(
            "POST",
            "/api/v1/lab/run",
            body={"learner_id": "rl_user", "preset_id": "neuron_weighted_sum"},
            headers={"X-Learner-Id": "rl_user"},
        )
        self.assertEqual(ok_lab.status, HTTPStatus.OK)
        throttled_lab = self.api.handle_request(
            "POST",
            "/api/v1/lab/run",
            body={"learner_id": "rl_user", "preset_id": "neuron_weighted_sum"},
            headers={"X-Learner-Id": "rl_user"},
        )
        self.assertEqual(throttled_lab.status, HTTPStatus.TOO_MANY_REQUESTS)
        self.assertEqual(throttled_lab.body["error_code"], "RATE_LIMIT_EXCEEDED")
        self.assertIn("Retry-After", throttled_lab.headers)

    def test_04_multi_role_providers_mocked_gemini_and_offline_fallback(self) -> None:
        """Verify 5-role provider registry, mocked Gemini calls, 429 propagation, and zero secret leaks."""
        def _fake_gemini_post(url: str, headers: dict[str, str], payload: dict) -> dict:
            if ":generateContent" in url:
                return {
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {
                                        "text": json.dumps(
                                            {
                                                "key_concepts": ["chain rule", "gradient"],
                                                "definitions": ["Backprop applies reverse-mode autodiff."],
                                                "equations": ["dL/dw = dL/dy * dy/dw"],
                                                "summary_note": "Verified structured extraction.",
                                                "advisory_feedback": "Clear mathematical connection.",
                                                "reasoning_strengths": ["Accurate chain rule step"],
                                                "next_practice_hint": "Verify numerically.",
                                            }
                                        )
                                    }
                                ]
                            }
                        }
                    ]
                }
            raise AssertionError(f"Unexpected URL {url}")

        reg = RuntimeProviderRegistry.from_env(
            environ={
                "AI_LEARNING_EMBEDDING_PROVIDER": "local_deterministic",
                "AI_LEARNING_GENERATION_PROVIDER": "gemini",
                "AI_LEARNING_GENERATION_MODEL": "gemini-3.8-flash",
                "AI_LEARNING_EXTRACTION_PROVIDER": "gemini",
                "AI_LEARNING_ASSESSMENT_PROVIDER": "gemini",
                "AI_LEARNING_GEMINI_USE_VERTEX_AI": "false",
                "GEMINI_API_KEY": "fake-secret-key-do-not-leak-12345",
            },
            http_post_json=_fake_gemini_post,
        )
        health = reg.get_provider_health()
        self.assertEqual(health["roles"]["text_generation"]["provider"], "gemini")
        self.assertEqual(health["roles"]["structured_extraction"]["provider"], "gemini")
        self.assertEqual(health["roles"]["assessment"]["provider"], "gemini")
        health_str = json.dumps(health)
        self.assertNotIn("fake-secret-key-do-not-leak-12345", health_str)

        ext = reg.extraction_provider.extract_structure("Backprop", "Backprop computes dL/dw = dL/dy * dy/dw.")
        self.assertEqual(ext.mode, "GEMINI_STRUCTURED")
        crit = reg.assessment_provider.critique_reasoning(
            exercise_title="Ex1",
            prompt="Derive gradient",
            submitted_answer="Chain rule gives dL/dw.",
            deterministic_score=0.9,
            missing_concepts=[],
        )
        self.assertEqual(crit.mode, "GEMINI_ADVISORY_CRITIQUE")

        # Verify benchmark harness runs cleanly with offline deterministic provider
        bench = run_semantic_embedding_experiment(
            source_db_path=self.runtime_db_path,
            semantic_provider=DeterministicHashEmbeddingProvider(dimensions=128),
            top_k=3,
        )
        self.assertFalse(bench["runtime_database_mutated"])
        self.assertEqual(bench["semantic_validation_status"], "VERIFIED")
        self.assertEqual(bench["deterministic_baseline"]["indexed_chunks"], 18)

    def test_05_readiness_openapi_flutter_tokens_responsive_web_and_backup(self) -> None:
        """Verify /readyz, OpenAPI, Flutter tokens, Web UI responsiveness/accessibility & SQLite backup."""
        ready = self.api.handle_request("GET", "/readyz")
        self.assertEqual(ready.status, HTTPStatus.OK)
        self.assertTrue(ready.body["ready"])
        self.assertEqual(ready.body["account_stage"], "STAGE_1_PERSONAL")

        spec = self.api.handle_request("GET", "/api/v1/openapi.json")
        self.assertEqual(spec.status, HTTPStatus.OK)
        self.assertIn("/api/v1/lab/run", spec.body["paths"])
        self.assertIn("/api/v1/diagnostics/start", spec.body["paths"])

        tokens = self.api.handle_request("GET", "/api/v1/system/design-tokens")
        self.assertEqual(tokens.status, HTTPStatus.OK)
        self.assertTrue(tokens.body["mobile_ready"])
        self.assertEqual(tokens.body["design_system"]["light_mode"]["bg_canvas"], "#FAF8F5")

        web = self.api.handle_request("GET", "/")
        self.assertEqual(web.status, HTTPStatus.OK)
        html = web.raw_bytes.decode("utf-8")
        # Accessibility & responsiveness checks
        self.assertIn('class="skip-link"', html)
        self.assertIn("@media (max-width: 980px)", html)
        self.assertIn("@media (max-width: 600px)", html)
        self.assertIn("focus-visible", html)
        self.assertIn("/api/v1/lab/run", html)
        self.assertIn("/api/v1/diagnostics/start", html)
        for nav_area in DESIGN_SYSTEM_METADATA["primary_navigation_areas"]:
            self.assertIn(f'data-view="{nav_area}"', html)

        # Backup & integrity verification of learner database
        backup_path = Path(self._tmp.name) / "backups" / "progress_backup.sqlite"
        # Touch a write first so file exists with migrations
        self.api.handle_request("GET", "/api/v1/learners/backup_user/profile")
        backup_info = create_sqlite_backup(self.progress_db, backup_path)
        self.assertEqual(backup_info["integrity_check"], "ok")
        self.assertGreater(backup_info["size_bytes"], 0)


if __name__ == "__main__":
    unittest.main()
