"""Production Web Application UI for the AI Research & Learning Platform (Task 038).

Preserves the "Scholarly Paper & Carbon Studio" Light/Dark design system (Task 036)
and connects every product surface directly to versioned `/api/v1/*` backend endpoints
shared with future Flutter mobile clients:
- HOME: Personalized learning dashboard, active goal, diagnostic readiness, progress & next action
- LEARN: Prerequisite diagnostic, My Learning path & DAG, Lesson Studio, Math Perspectives,
         Teaching Agent across 5 depths, Exercises & Mastery assessment
- RESEARCH: 9-stage Control Plane, Semantic & Metadata search (strict full-text vs metadata-only
            provenance distinction), and 9-domain Syllabus Matrix
- AI AGENTS: 5-Role Runtime Provider Health, 7 governed agents, and workflow run traces
- LAB: Safe controlled Mathematical & Neural Network Learning Lab with SVG plots
- PLATFORM INTELLIGENCE: Strictly read-only diagnostic Q&A & telemetry
"""

from __future__ import annotations

DESIGN_SYSTEM_METADATA = {
    "design_system_name": "Scholarly Paper & Carbon Studio",
    "inspiration_references": [
        "DeepLearning.AI (warm coral-terracotta energy, structured course & lab progression)",
        "Distill.pub (editorial typography, high-contrast scholarly legibility, citation clarity)",
        "Semantic Scholar & arXiv Labs (evidence tier badges, provenance chips, structured metadata)",
    ],
    "light_mode": {
        "bg_canvas": "#FAF8F5",
        "bg_surface": "#FFFFFF",
        "bg_surface_alt": "#F3EFEA",
        "text_primary": "#18181B",
        "text_secondary": "#52525B",
        "accent_primary": "#C84B31",
        "accent_secondary": "#1E6F5C",
        "border": "#E4DFD3",
    },
    "dark_mode": {
        "bg_canvas": "#121316",
        "bg_surface": "#1A1C20",
        "bg_surface_alt": "#23262D",
        "text_primary": "#F4F3EF",
        "text_secondary": "#A1A1AA",
        "accent_primary": "#E26D52",
        "accent_secondary": "#34A88E",
        "border": "#2E323B",
    },
    "primary_navigation_areas": [
        "HOME",
        "LEARN",
        "RESEARCH",
        "AI AGENTS",
        "LAB",
        "PLATFORM INTELLIGENCE",
    ],
}


def render_learning_web_app_html() -> str:
    """Return the self-contained responsive HTML/CSS/JS application served at `/` and `/app`."""
    return """<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>AI Research Learning Platform — Deep Understanding from First Principles</title>
  <script>
    (function() {
      try {
        var saved = localStorage.getItem('ai_learning_theme');
        if (saved === 'dark' || saved === 'light') {
          document.documentElement.setAttribute('data-theme', saved);
        } else if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
          document.documentElement.setAttribute('data-theme', 'dark');
        } else {
          document.documentElement.setAttribute('data-theme', 'light');
        }
      } catch (e) {
        document.documentElement.setAttribute('data-theme', 'light');
      }
    })();
  </script>
  <style>
    :root,
    html[data-theme="light"] {
      --bg-canvas: #FAF8F5;
      --bg-header: #F3EFEA;
      --bg-sidebar: #F5F2EB;
      --bg-surface: #FFFFFF;
      --bg-surface-alt: #F3EFEA;
      --bg-code: #F0ECE1;
      --text-primary: #18181B;
      --text-secondary: #52525B;
      --text-muted: #71717A;
      --accent-primary: #C84B31;
      --accent-primary-hover: #A83820;
      --accent-primary-soft: rgba(200, 75, 49, 0.10);
      --accent-secondary: #1E6F5C;
      --accent-secondary-soft: rgba(30, 111, 92, 0.10);
      --border: #E4DFD3;
      --border-strong: #CFC7B4;
      --success-bg: #DCFCE7;
      --success-text: #166534;
      --warn-bg: #FEF3C7;
      --warn-text: #92400E;
      --warn-border: #D97706;
      --info-bg: #E0F2FE;
      --info-text: #075985;
      --danger-bg: #FEE2E2;
      --danger-text: #991B1B;
      --danger-border: #DC2626;
      --shadow-card: 0 1px 3px rgba(24, 24, 27, 0.06), 0 1px 2px rgba(24, 24, 27, 0.04);
      --font-sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      --font-serif: "Newsreader", "Georgia", "Cambria", "Times New Roman", serif;
      --font-mono: "JetBrains Mono", "Fira Code", "SFMono-Regular", Consolas, monospace;
    }

    html[data-theme="dark"] {
      --bg-canvas: #121316;
      --bg-header: #16181C;
      --bg-sidebar: #16181C;
      --bg-surface: #1A1C20;
      --bg-surface-alt: #23262D;
      --bg-code: #14161A;
      --text-primary: #F4F3EF;
      --text-secondary: #A1A1AA;
      --text-muted: #71717A;
      --accent-primary: #E26D52;
      --accent-primary-hover: #F08066;
      --accent-primary-soft: rgba(226, 109, 82, 0.15);
      --accent-secondary: #34A88E;
      --accent-secondary-soft: rgba(52, 168, 142, 0.15);
      --border: #2E323B;
      --border-strong: #3F4451;
      --success-bg: rgba(22, 101, 52, 0.35);
      --success-text: #86EFAC;
      --warn-bg: rgba(146, 64, 14, 0.30);
      --warn-text: #FDE68A;
      --warn-border: #F59E0B;
      --info-bg: rgba(30, 111, 92, 0.30);
      --info-text: #99F6E4;
      --danger-bg: rgba(153, 27, 27, 0.35);
      --danger-text: #FCA5A5;
      --danger-border: #EF4444;
      --shadow-card: 0 2px 6px rgba(0, 0, 0, 0.35);
    }

    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: var(--font-sans);
      background: var(--bg-canvas);
      color: var(--text-primary);
      line-height: 1.6;
      transition: background-color 0.18s ease, color 0.18s ease;
    }

    .skip-link {
      position: absolute;
      left: -999px;
      top: 0;
      background: var(--accent-primary);
      color: #fff;
      padding: 0.45rem 0.75rem;
      z-index: 100;
    }
    .skip-link:focus { left: 0.5rem; top: 0.5rem; }

    header.platform-header {
      background: var(--bg-header);
      border-bottom: 1px solid var(--border);
      padding: 0.75rem 1.5rem;
      display: flex;
      flex-direction: column;
      gap: 0.65rem;
      position: sticky;
      top: 0;
      z-index: 50;
    }
    .header-top-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 0.85rem;
    }
    .brand-title-group h1 {
      margin: 0;
      font-family: var(--font-serif);
      font-size: 1.35rem;
      font-weight: 700;
      color: var(--text-primary);
      letter-spacing: -0.01em;
    }
    .brand-title-group h1 span.brand-accent { color: var(--accent-primary); }
    .subtitle { font-size: 0.84rem; color: var(--text-secondary); }
    .header-controls {
      display: flex;
      align-items: center;
      gap: 0.55rem;
      flex-wrap: wrap;
    }
    nav.primary-nav {
      display: flex;
      gap: 0.35rem;
      flex-wrap: wrap;
      border-top: 1px solid var(--border);
      padding-top: 0.55rem;
    }
    button.nav-tab {
      background: transparent;
      color: var(--text-secondary);
      border: 1px solid transparent;
      border-radius: 6px;
      padding: 0.4rem 0.85rem;
      font-size: 0.83rem;
      font-weight: 600;
      letter-spacing: 0.02em;
      cursor: pointer;
    }
    button.nav-tab:hover { background: var(--bg-surface-alt); color: var(--text-primary); }
    button.nav-tab.active {
      background: var(--accent-primary-soft);
      color: var(--accent-primary);
      border-color: var(--accent-primary);
    }
    button.theme-toggle {
      background: var(--bg-surface);
      color: var(--text-primary);
      border: 1px solid var(--border-strong);
      border-radius: 999px;
      padding: 0.35rem 0.85rem;
      font-size: 0.8rem;
      font-weight: 600;
      cursor: pointer;
    }
    button.theme-toggle:hover { border-color: var(--accent-primary); color: var(--accent-primary); }

    .platform-view { display: none; }
    .platform-view.active-view { display: block; }
    .container-wide { max-width: 1440px; margin: 0 auto; padding: 1.25rem 1.5rem; }
    .layout {
      display: grid;
      grid-template-columns: 350px 1fr;
      min-height: calc(100vh - 118px);
    }
    aside {
      background: var(--bg-sidebar);
      border-right: 1px solid var(--border);
      padding: 1.15rem;
      overflow-y: auto;
    }
    main.learn-main {
      padding: 1.25rem;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 1.25rem;
    }
    @media (max-width: 980px) {
      .layout { grid-template-columns: 1fr; }
      aside { border-right: none; border-bottom: 1px solid var(--border); }
    }
    @media (max-width: 600px) {
      header.platform-header, .container-wide, main.learn-main { padding: 0.75rem; }
      button.nav-tab { padding: 0.35rem 0.6rem; font-size: 0.78rem; }
    }

    .card {
      background: var(--bg-surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1.1rem 1.35rem;
      box-shadow: var(--shadow-card);
    }
    .card h2, .card h3 {
      margin-top: 0;
      font-family: var(--font-serif);
      color: var(--text-primary);
      border-bottom: 1px solid var(--border);
      padding-bottom: 0.45rem;
    }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 1.1rem; }
    .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }
    .grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.9rem; }
    @media (max-width: 960px) {
      .grid-2, .grid-3, .grid-4 { grid-template-columns: 1fr; }
    }

    .stat-box {
      background: var(--bg-surface-alt);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.85rem 1rem;
    }
    .stat-box .stat-label {
      font-size: 0.76rem;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--text-secondary);
      font-weight: 600;
    }
    .stat-box .stat-value {
      font-size: 1.4rem;
      font-weight: 700;
      color: var(--accent-primary);
      margin-top: 0.2rem;
    }

    label { display: block; font-size: 0.84rem; font-weight: 600; color: var(--text-secondary); margin-bottom: 0.25rem; }
    input[type="text"], input[type="number"], textarea, select {
      width: 100%;
      background: var(--bg-canvas);
      color: var(--text-primary);
      border: 1px solid var(--border-strong);
      border-radius: 6px;
      padding: 0.5rem 0.7rem;
      font-size: 0.9rem;
      font-family: var(--font-sans);
      margin-bottom: 0.65rem;
    }
    button:focus-visible, input:focus-visible, textarea:focus-visible, select:focus-visible {
      outline: 2px solid var(--accent-primary);
      outline-offset: 2px;
    }
    button {
      background: var(--accent-primary);
      color: #FFFFFF;
      border: 1px solid transparent;
      border-radius: 6px;
      padding: 0.5rem 0.95rem;
      font-size: 0.88rem;
      font-weight: 600;
      cursor: pointer;
    }
    button:hover { background: var(--accent-primary-hover); }
    button.secondary {
      background: var(--bg-surface-alt);
      color: var(--text-primary);
      border: 1px solid var(--border-strong);
    }
    button.secondary:hover { border-color: var(--accent-primary); color: var(--accent-primary); }
    button.chip-btn {
      background: var(--bg-surface-alt);
      color: var(--text-primary);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 0.3rem 0.75rem;
      font-size: 0.78rem;
      margin: 0.2rem;
    }
    button.chip-btn:hover { border-color: var(--accent-primary); color: var(--accent-primary); }

    .badge {
      display: inline-block;
      padding: 0.18rem 0.55rem;
      border-radius: 999px;
      font-size: 0.74rem;
      font-weight: 600;
      background: var(--bg-surface-alt);
      color: var(--text-primary);
      border: 1px solid var(--border);
    }
    .badge.COMPLETED, .badge.ACTIVE, .badge.MASTERED {
      background: var(--success-bg);
      color: var(--success-text);
      border-color: transparent;
    }
    .badge.PRACTICING, .badge.DISCOVERY_ONLY, .badge.DEVELOPING {
      background: var(--warn-bg);
      color: var(--warn-text);
      border-color: transparent;
    }
    .badge.IN_PROGRESS { background: var(--info-bg); color: var(--info-text); border-color: transparent; }
    .badge.GAP { background: var(--danger-bg); color: var(--danger-text); border-color: transparent; }

    .lesson-item {
      padding: 0.6rem 0.75rem;
      border: 1px solid var(--border);
      border-radius: 8px;
      margin-bottom: 0.5rem;
      cursor: pointer;
      background: var(--bg-surface);
    }
    .lesson-item:hover, .lesson-item.active {
      border-color: var(--accent-primary);
      background: var(--accent-primary-soft);
    }
    .disclaimer {
      font-size: 0.82rem;
      color: var(--warn-text);
      background: var(--warn-bg);
      border-left: 3px solid var(--warn-border);
      padding: 0.55rem 0.8rem;
      margin: 0.5rem 0;
      border-radius: 4px;
    }
    .error-banner {
      font-size: 0.84rem;
      color: var(--danger-text);
      background: var(--danger-bg);
      border-left: 3px solid var(--danger-border);
      padding: 0.6rem 0.85rem;
      border-radius: 4px;
      margin: 0.5rem 0;
    }
    .citation-chip {
      font-size: 0.82rem;
      background: var(--accent-secondary-soft);
      border: 1px solid var(--accent-secondary);
      border-radius: 6px;
      padding: 0.45rem 0.7rem;
      margin-bottom: 0.45rem;
    }
    .prereq-edge {
      font-family: var(--font-mono);
      font-size: 0.8rem;
      padding: 0.3rem 0.55rem;
      background: var(--bg-code);
      border: 1px solid var(--border);
      border-radius: 4px;
      margin-bottom: 0.35rem;
    }
    .pipeline-stage-row { display: flex; flex-wrap: wrap; gap: 0.45rem; margin: 0.65rem 0; }
    .pipeline-stage-pill {
      background: var(--bg-surface-alt);
      border: 1px solid var(--border-strong);
      border-radius: 6px;
      padding: 0.4rem 0.65rem;
      font-size: 0.78rem;
    }
    table.data-table { width: 100%; border-collapse: collapse; font-size: 0.85rem; margin-top: 0.5rem; }
    table.data-table th, table.data-table td {
      border: 1px solid var(--border);
      padding: 0.5rem 0.65rem;
      text-align: left;
      vertical-align: top;
    }
    table.data-table th { background: var(--bg-surface-alt); font-weight: 600; color: var(--text-secondary); }
    code {
      font-family: var(--font-mono);
      font-size: 0.83em;
      background: var(--bg-code);
      padding: 0.1rem 0.35rem;
      border-radius: 4px;
    }
    pre {
      white-space: pre-wrap;
      font-family: var(--font-mono);
      background: var(--bg-code);
      padding: 0.8rem;
      border-radius: 6px;
      border: 1px solid var(--border);
      font-size: 0.84rem;
    }
  </style>
</head>
<body>
  <a class="skip-link" href="#main-content-anchor">Skip to main workspace</a>
  <header class="platform-header">
    <div class="header-top-row">
      <div class="brand-title-group">
        <h1><span class="brand-accent">AI Research</span> &amp; First-Principles Learning Studio</h1>
        <div class="subtitle">Personal-First • Evidence-Grounded • API-First &amp; Mobile-Ready (/api/v1)</div>
      </div>
      <div class="header-controls">
        <span id="active-learner-badge" class="badge">Learner: default_learner</span>
        <span id="active-curriculum-badge" class="badge">No Curriculum Loaded</span>
        <button id="theme-toggle-btn" class="theme-toggle" onclick="toggleTheme()" aria-label="Toggle Light or Dark Theme">
          <span id="theme-toggle-label">Theme: Scholarly Light</span>
        </button>
      </div>
    </div>
    <nav class="primary-nav" aria-label="Primary Platform Navigation">
      <button class="nav-tab active" id="nav-btn-HOME" data-view="HOME" onclick="switchView('HOME')">HOME</button>
      <button class="nav-tab" id="nav-btn-LEARN" data-view="LEARN" onclick="switchView('LEARN')">LEARN</button>
      <button class="nav-tab" id="nav-btn-RESEARCH" data-view="RESEARCH" onclick="switchView('RESEARCH')">RESEARCH</button>
      <button class="nav-tab" id="nav-btn-AI-AGENTS" data-view="AI AGENTS" onclick="switchView('AI AGENTS')">AI AGENTS</button>
      <button class="nav-tab" id="nav-btn-LAB" data-view="LAB" onclick="switchView('LAB')">LAB</button>
      <button class="nav-tab" id="nav-btn-PLATFORM-INTELLIGENCE" data-view="PLATFORM INTELLIGENCE" onclick="switchView('PLATFORM INTELLIGENCE')">PLATFORM INTELLIGENCE</button>
    </nav>
  </header>

  <div id="main-content-anchor"></div>

  <!-- ====================================================================
       VIEW 1: HOME (Personalized Learning Dashboard)
       ==================================================================== -->
  <div id="view-HOME" class="platform-view active-view container-wide">
    <div class="card" style="margin-bottom: 1.15rem;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.6rem;">
        <h2 style="margin:0;border:none;padding:0;">Learner Dashboard</h2>
        <button class="secondary" onclick="loadHomeDashboard()">Refresh Dashboard</button>
      </div>
      <p class="subtitle">Live state loaded from backend <code>/api/v1/learners/{id}/dashboard</code> and <code>/api/v1/platform/context</code>.</p>
      <div id="home-kpi-grid" class="grid-4" style="margin-top: 0.75rem;">
        <div class="stat-box"><div class="stat-label">Active Goal</div><div class="stat-value" id="home-stat-goal" style="font-size:1rem;">Loading...</div><div class="subtitle" id="home-stat-goal-sub">—</div></div>
        <div class="stat-box"><div class="stat-label">Curriculum Progress</div><div class="stat-value" id="home-stat-progress">—</div><div class="subtitle" id="home-stat-progress-sub">Objectives demonstrated</div></div>
        <div class="stat-box"><div class="stat-label">Diagnostic Status</div><div class="stat-value" id="home-stat-diag">—</div><div class="subtitle" id="home-stat-diag-sub">7-domain prerequisite check</div></div>
        <div class="stat-box"><div class="stat-label">Knowledge Corpus</div><div class="stat-value" id="home-stat-corpus">—</div><div class="subtitle" id="home-stat-corpus-sub">Indexed chunks &amp; sources</div></div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <h3>Recommended Next Action &amp; Knowledge Gaps</h3>
        <div id="home-next-action-box"><p class="subtitle">Loading learner telemetry...</p></div>
        <div style="margin-top:0.85rem;display:flex;gap:0.55rem;flex-wrap:wrap;">
          <button onclick="switchView('LEARN')">Go to Lesson Studio &amp; Diagnostic</button>
          <button class="secondary" onclick="switchView('LAB')">Open Mathematical Lab</button>
        </div>
      </div>

      <div class="card">
        <h3>First-Principles Launchpad: Neural Networks Journey</h3>
        <p class="subtitle">Start with prerequisite diagnosis (arithmetic through basic ML), build your personalized curriculum, explore multi-perspective math, and verify understanding in the Lab.</p>
        <div class="grid-2" style="margin-top:0.5rem;">
          <div class="stat-box">
            <strong>1. Diagnose Foundations</strong>
            <div class="subtitle">7 foundational math &amp; Python checks identify exact gaps before backprop.</div>
          </div>
          <div class="stat-box">
            <strong>2. Learn + Experiment</strong>
            <div class="subtitle">5 explanation depths, SVG computational graphs, and live numeric simulations.</div>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- ====================================================================
       VIEW 2: LEARN (Goal -> Diagnostic -> Curriculum -> Lesson Studio -> Practice)
       ==================================================================== -->
  <div id="view-LEARN" class="platform-view">
    <div class="layout">
      <aside id="curriculum-overview-panel" aria-label="Learning Navigation and Goals">
        <h3>1. Learning Dashboard</h3>
        <label for="learner-id-input">Learner ID (Personal / Public-Ready)</label>
        <input id="learner-id-input" type="text" value="default_learner" />
        <label for="goal-input">Learning Goal</label>
        <textarea id="goal-input" rows="3">Teach me neural networks from first principles. I want to understand the mathematics and eventually implement and research neural networks.</textarea>
        <label for="desired-depth-select">Target Depth</label>
        <select id="desired-depth-select">
          <option value="foundational_intuition">Foundational Intuition</option>
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
          <option value="research_level" selected>Research Level</option>
        </select>
        <div style="display:flex;gap:0.45rem;flex-wrap:wrap;">
          <button id="generate-curriculum-btn" onclick="generateCurriculum()">Create Goal &amp; Curriculum</button>
          <button class="secondary" onclick="startPrerequisiteDiagnostic()">Diagnose Foundations</button>
        </div>

        <hr style="border-color: var(--border); margin: 1rem 0;" />
        <h3>2. Curriculum &amp; Prerequisites</h3>
        <div id="curriculum-tracks-list"><p class="subtitle">Create or load a goal to view your personalized learning path.</p></div>
        <h4>Prerequisite Graph (DAG)</h4>
        <div id="prerequisite-graph-view"></div>
      </aside>

      <main class="learn-main">
        <!-- Diagnostic Wizard Card -->
        <section class="card" id="diagnostic-card" style="display:none;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <h2 style="margin:0;border:none;padding:0;">Prerequisite Knowledge Diagnostic (7 Foundations)</h2>
            <button class="secondary" onclick="document.getElementById('diagnostic-card').style.display='none'">Hide</button>
          </div>
          <p class="subtitle">Evaluates arithmetic, functions/graphs, linear algebra, calculus, probability, Python, and basic ML without assuming prior background.</p>
          <div id="diagnostic-questions-container"></div>
          <button id="submit-diagnostic-btn" onclick="submitPrerequisiteDiagnostic()">Evaluate Diagnostic</button>
          <div id="diagnostic-result-container" style="margin-top:0.85rem;"></div>
        </section>

        <!-- Recommendation & Progress Overview -->
        <section class="card" id="learning-progress-view">
          <h2>6. Learning Progress &amp; Next Lesson Recommendation</h2>
          <div id="recommendation-banner" class="disclaimer">Create or load a curriculum to compute your evidence-grounded next recommendation.</div>
          <div id="progress-metrics" class="grid-2"></div>
        </section>

        <!-- Lesson Studio + Mathematical Perspectives -->
        <section class="card" id="lesson-workspace">
          <h2>3. Lesson Workspace &amp; Studio</h2>
          <div id="lesson-detail-container"><p class="subtitle">Select a lesson from the curriculum sidebar to open its objectives, verified citations, and mathematical representations.</p></div>
          <div id="lesson-math-perspectives-container" style="margin-top: 1rem;"></div>
        </section>

        <div class="grid-2">
          <!-- Teaching Agent -->
          <section class="card" id="teaching-agent-conversation">
            <h2>4. Teaching Agent Conversation</h2>
            <div class="disclaimer">Explanation depth controls pedagogical style only; Primary Evidence (`[chk_...]`) is always separated from AI interpretation.</div>
            <label for="explanation-depth-select">Explanation Depth</label>
            <select id="explanation-depth-select">
              <option value="foundational_intuition">1. Foundational Intuition</option>
              <option value="beginner">2. Beginner</option>
              <option value="intermediate" selected>3. Intermediate</option>
              <option value="advanced">4. Advanced</option>
              <option value="research_level">5. Research Level</option>
            </select>
            <label for="teach-question-input">Ask the Teaching Agent</label>
            <textarea id="teach-question-input" rows="3" placeholder="Ask about intuition, derivations, edge cases, or research papers..."></textarea>
            <button id="ask-teaching-agent-btn" onclick="askTeachingAgent()">Ask Teaching Agent</button>
            <div id="teaching-response-container" style="margin-top: 1rem;"></div>
          </section>

          <!-- Practice & Assessment -->
          <section class="card" id="exercise-assessment-interface">
            <h2>5. Exercise &amp; Rubric Assessment</h2>
            <div class="disclaimer">Answer correctness, explanation quality, reasoning quality, and misconceptions are evaluated separately; one answer never claims full mastery.</div>
            <label for="exercise-select">Select Lesson Exercise</label>
            <select id="exercise-select" onchange="renderSelectedExercise()"></select>
            <div id="exercise-prompt-box" style="margin-bottom: 0.75rem;"></div>
            <label for="assessment-answer-input">Your Reasoning &amp; Solution</label>
            <textarea id="assessment-answer-input" rows="4" placeholder="Write your conceptual, mathematical, or practical derivation..."></textarea>
            <button id="submit-assessment-btn" onclick="submitAssessment()">Submit for Assessment</button>
            <div id="assessment-result-container" style="margin-top: 1rem;"></div>
          </section>
        </div>
      </main>
    </div>
  </div>

  <!-- ====================================================================
       VIEW 3: RESEARCH (Control Plane, Semantic & Metadata Search, Syllabus Matrix)
       ==================================================================== -->
  <div id="view-RESEARCH" class="platform-view container-wide">
    <div class="card" style="margin-bottom: 1.15rem;">
      <h2>Governed Source Control Plane &amp; Ingestion Pipeline</h2>
      <p class="subtitle">Uncollected seed metadata is strictly distinguished from primary extracted chunks; <strong>The Batch (SRC-THE-BATCH)</strong> remains discovery-only.</p>
      <div id="control-plane-stages-bar" class="pipeline-stage-row"></div>
      <div id="control-plane-sources-table"></div>
    </div>

    <div class="grid-2">
      <div class="card">
        <h3>Research Evidence &amp; Semantic Chunk Search</h3>
        <label for="research-search-input">Query Indexed Knowledge &amp; Resource Metadata</label>
        <input id="research-search-input" type="text" value="backpropagation chain rule" placeholder="Search concepts, equations, or paper titles..." />
        <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
          <button onclick="searchSemanticChunks()">Search Vector Evidence</button>
          <button class="secondary" onclick="searchResearchLibrary()">Browse Metadata Catalog</button>
        </div>
        <div id="research-search-results" style="margin-top: 0.85rem;"></div>
      </div>

      <div class="card">
        <h3>9-Domain Syllabus Intelligence</h3>
        <div id="syllabus-coverage-container"></div>
      </div>
    </div>
  </div>

  <!-- ====================================================================
       VIEW 4: AI AGENTS (Provider Health + Governed Agents + Run Traces)
       ==================================================================== -->
  <div id="view-AI-AGENTS" class="platform-view container-wide">
    <div class="card" style="margin-bottom: 1.15rem;">
      <h2>5-Role Runtime AI Provider Readiness</h2>
      <p class="subtitle">Independently configured for Embeddings, Text Generation, Structured Extraction, Advisory Assessment, and Reranking (credentials never exposed).</p>
      <div id="provider-health-grid" class="grid-3"></div>
    </div>
    <div class="card" style="margin-bottom: 1.15rem;">
      <h2>Governed Learning Agents</h2>
      <div id="agents-catalog-grid" class="grid-2"></div>
    </div>
    <div class="card">
      <h3>Recent Workflow Traces</h3>
      <button class="secondary" onclick="loadAgentsAndRuns()">Refresh Agents &amp; Providers</button>
      <div id="workflow-runs-container" style="margin-top: 0.85rem;"></div>
    </div>
  </div>

  <!-- ====================================================================
       VIEW 5: LAB (Controlled Mathematical & Neural Network Learning Lab)
       ==================================================================== -->
  <div id="view-LAB" class="platform-view container-wide">
    <div class="grid-2">
      <div class="card">
        <h2>Interactive Neural &amp; Math Learning Lab</h2>
        <p class="subtitle">Safe, bounded pure-Python execution backed by <code>/api/v1/lab/run</code>. Adjust parameters to inspect weights, activations, derivatives, and gradient descent behavior.</p>
        <label for="lab-preset-select">Select Experiment Preset</label>
        <select id="lab-preset-select" onchange="renderLabParameterForm()"></select>
        <div id="lab-params-form"></div>
        <button id="run-lab-btn" onclick="runLabExperiment()">Run Controlled Experiment</button>
      </div>
      <div class="card">
        <h2>Experiment Output &amp; Visualization</h2>
        <div id="lab-result-container"><p class="subtitle">Select a preset and click Run Controlled Experiment.</p></div>
        <div id="lab-chart-container" style="margin-top:0.85rem;"></div>
      </div>
    </div>
    <div class="card" style="margin-top: 1.15rem;">
      <h3>Persisted Experiment History &amp; Syllabus Alignment</h3>
      <div id="lab-history-list" style="margin-bottom:0.85rem;"></div>
      <div id="lab-domains-list"></div>
    </div>
  </div>

  <!-- ====================================================================
       VIEW 6: PLATFORM INTELLIGENCE (Strictly Read-Only Diagnostics)
       ==================================================================== -->
  <div id="view-PLATFORM-INTELLIGENCE" class="platform-view container-wide">
    <div class="card" style="margin-bottom: 1.15rem;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
        <h2 style="border:none;margin:0;padding:0;">Platform Intelligence Agent (Read-Only)</h2>
        <span class="badge ACTIVE">Guardrail: Mutation Forbidden</span>
      </div>
      <div style="margin: 0.75rem 0;">
        <button class="chip-btn" onclick="askPresetPlatformQuestion('What sources are currently approved and indexed?')">1. Approved &amp; Indexed Sources</button>
        <button class="chip-btn" onclick="askPresetPlatformQuestion('Which AI topics have weak source coverage?')">2. Weak Coverage</button>
        <button class="chip-btn" onclick="askPresetPlatformQuestion('What is the status of the RAG index and knowledge store?')">3. RAG Status</button>
        <button class="chip-btn" onclick="askPresetPlatformQuestion('Which exercises are failing most often?')">4. Exercise Bottlenecks</button>
      </div>
      <label for="platform-intel-question-input">Diagnostic Question</label>
      <textarea id="platform-intel-question-input" rows="2">What is the status of the RAG index and knowledge store?</textarea>
      <button id="ask-platform-intel-btn" onclick="askPlatformIntelligence()">Ask Platform Intelligence</button>
      <div id="platform-intel-response-box" style="margin-top: 1rem;"></div>
    </div>
    <div class="card">
      <h3>Live Platform Context Snapshot</h3>
      <button class="secondary" onclick="loadPlatformContextSnapshot()">Refresh Snapshot</button>
      <div id="platform-context-snapshot-box" style="margin-top: 0.85rem;"></div>
    </div>
  </div>

  <script>
    let currentCurriculum = null;
    let currentLessonId = null;
    let currentExercises = [];
    let currentProgressMap = {};
    let currentDiagnostic = null;
    let labPresets = [];
    let activeView = 'HOME';

    function updateThemeToggleLabel() {
      const current = document.documentElement.getAttribute('data-theme') || 'light';
      const label = document.getElementById('theme-toggle-label');
      if (label) {
        label.textContent = current === 'dark' ? 'Theme: Carbon Dark' : 'Theme: Scholarly Light';
      }
    }

    function toggleTheme() {
      const current = document.documentElement.getAttribute('data-theme') || 'light';
      const next = current === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      try { localStorage.setItem('ai_learning_theme', next); } catch (e) {}
      updateThemeToggleLabel();
    }

    function switchView(viewName) {
      activeView = viewName;
      const views = ['HOME', 'LEARN', 'RESEARCH', 'AI AGENTS', 'LAB', 'PLATFORM INTELLIGENCE'];
      for (const v of views) {
        const el = document.getElementById('view-' + v.replace(/\\s+/g, '-'));
        const btn = document.getElementById('nav-btn-' + v.replace(/\\s+/g, '-'));
        if (el) el.classList.toggle('active-view', v === viewName);
        if (btn) btn.classList.toggle('active', v === viewName);
      }
      if (viewName === 'HOME') loadHomeDashboard();
      else if (viewName === 'RESEARCH') loadResearchControlPlaneAndSyllabus();
      else if (viewName === 'AI AGENTS') loadAgentsAndRuns();
      else if (viewName === 'LAB') loadLabView();
      else if (viewName === 'PLATFORM INTELLIGENCE') loadPlatformContextSnapshot();
    }

    function getLearnerId() {
      const input = document.getElementById('learner-id-input');
      const val = (input && input.value.trim()) || 'default_learner';
      try { localStorage.setItem('ai_learning_learner_id', val); } catch (e) {}
      return val;
    }

    function authHeaders(extra = {}) {
      return { 'X-Learner-Id': getLearnerId(), ...extra };
    }

    async function loadHomeDashboard() {
      const lid = getLearnerId();
      document.getElementById('active-learner-badge').textContent = 'Learner: ' + lid;
      try {
        const [dashResp, ctxResp] = await Promise.all([
          fetch(`/api/v1/learners/${encodeURIComponent(lid)}/dashboard`, { headers: authHeaders() }),
          fetch('/api/v1/platform/context')
        ]);
        const dash = await dashResp.json();
        const ctx = await ctxResp.json();
        const goals = dash.goals || [];
        const activeGoal = goals[0];
        document.getElementById('home-stat-goal').textContent = activeGoal ? activeGoal.desired_depth.replace('_', ' ') : 'Not Set';
        document.getElementById('home-stat-goal-sub').textContent = activeGoal ? activeGoal.goal_text.slice(0, 72) + (activeGoal.goal_text.length > 72 ? '...' : '') : 'Create a Neural Networks goal in LEARN';

        const prog = dash.active_progress;
        if (prog) {
          document.getElementById('home-stat-progress').textContent = `${prog.completed_count}/${prog.total_lessons} Lessons`;
          document.getElementById('home-stat-progress-sub').textContent = `${prog.total_demonstrated_objectives}/${prog.total_curriculum_objectives} objectives demonstrated`;
          document.getElementById('active-curriculum-badge').textContent = 'Curriculum: ' + prog.curriculum_id;
        } else {
          document.getElementById('home-stat-progress').textContent = '0/0';
          document.getElementById('home-stat-progress-sub').textContent = 'No active curriculum yet';
        }

        const diag = dash.latest_diagnostic;
        if (diag && diag.status === 'COMPLETED') {
          document.getElementById('home-stat-diag').textContent = `${Math.round((diag.overall_score || 0) * 100)}%`;
          document.getElementById('home-stat-diag-sub').textContent = `${(diag.identified_gaps || []).length} gap(s) • Rec: ${diag.recommended_depth}`;
        } else {
          document.getElementById('home-stat-diag').textContent = 'Pending';
          document.getElementById('home-stat-diag-sub').textContent = 'Run 7-domain diagnostic in LEARN';
        }

        const ks = ctx.knowledge_store || {};
        document.getElementById('home-stat-corpus').textContent = `${ks.curriculum_ready_chunks || 0} Chunks`;
        document.getElementById('home-stat-corpus-sub').textContent = `${ks.total_sources || 0} sources • ${ks.extracted_primary_documents || 0} extracted docs`;

        const box = document.getElementById('home-next-action-box');
        if (prog && prog.next_recommendation) {
          const rec = prog.next_recommendation;
          box.innerHTML = `
            <div class="disclaimer"><strong>Next Recommendation (${rec.recommendation_type}):</strong> ${rec.rationale}</div>
            <p class="subtitle"><strong>Focus Gaps:</strong> ${(prog.active_knowledge_gaps || []).slice(0, 4).join(' • ') || 'None flagged'}</p>
            ${rec.recommended_lesson_id ? `<button onclick="switchView('LEARN'); if(currentCurriculum) openLesson('${rec.recommended_lesson_id}')">Continue: ${rec.recommended_lesson_title}</button>` : ''}
          `;
        } else {
          box.innerHTML = `<div class="disclaimer">Start your personalized Neural Networks learning journey by diagnosing foundations or generating a curriculum in LEARN.</div>`;
        }
      } catch (err) {
        document.getElementById('home-next-action-box').innerHTML = `<div class="error-banner">Failed to load dashboard: ${err}</div>`;
      }
    }

    async function generateCurriculum() {
      const goal = document.getElementById('goal-input').value.trim();
      const depth = document.getElementById('desired-depth-select').value;
      const lid = getLearnerId();
      document.getElementById('active-learner-badge').textContent = 'Learner: ' + lid;
      const resp = await fetch(`/api/v1/learners/${encodeURIComponent(lid)}/goals`, {
        method: 'POST',
        headers: authHeaders({'Content-Type': 'application/json'}),
        body: JSON.stringify({ goal_text: goal, desired_depth: depth, diagnostic_id: currentDiagnostic ? currentDiagnostic.diagnostic_id : null })
      });
      const data = await resp.json();
      if (!resp.ok) {
        document.getElementById('recommendation-banner').innerHTML = `<div class="error-banner">${data.detail || 'Error creating goal'}</div>`;
        return;
      }
      if (data.curriculum) {
        currentCurriculum = data.curriculum;
        document.getElementById('active-curriculum-badge').textContent = 'Curriculum: ' + currentCurriculum.curriculum_id;
        await refreshProgress();
        renderCurriculumSidebar();
      }
    }

    async function startPrerequisiteDiagnostic() {
      const lid = getLearnerId();
      const resp = await fetch('/api/v1/diagnostics/start', {
        method: 'POST',
        headers: authHeaders({'Content-Type': 'application/json'}),
        body: JSON.stringify({ learner_id: lid, curriculum_id: currentCurriculum ? currentCurriculum.curriculum_id : null })
      });
      const data = await resp.json();
      currentDiagnostic = data.diagnostic;
      if (!currentDiagnostic) return;
      document.getElementById('diagnostic-card').style.display = 'block';
      document.getElementById('diagnostic-questions-container').innerHTML = currentDiagnostic.questions.map(q => `
        <div style="margin-bottom:0.8rem;">
          <label for="diag-${q.question_id}"><strong>${q.domain_label}:</strong> ${q.prompt}</label>
          <textarea id="diag-${q.question_id}" rows="2" placeholder="Explain your answer and reasoning..."></textarea>
        </div>
      `).join('');
      document.getElementById('diagnostic-result-container').innerHTML = '';
    }

    async function submitPrerequisiteDiagnostic() {
      if (!currentDiagnostic) return;
      const responses = {};
      for (const q of currentDiagnostic.questions) {
        const el = document.getElementById('diag-' + q.question_id);
        responses[q.question_id] = el ? el.value : '';
      }
      const resp = await fetch(`/api/v1/diagnostics/${encodeURIComponent(currentDiagnostic.diagnostic_id)}/submit`, {
        method: 'POST',
        headers: authHeaders({'Content-Type': 'application/json'}),
        body: JSON.stringify({ responses })
      });
      const data = await resp.json();
      const d = data.diagnostic;
      if (!d) return;
      currentDiagnostic = d;
      const domainBadges = Object.entries(d.domain_scores || {}).map(([k, v]) =>
        `<span class="badge ${v.status}" style="margin:0.15rem;">${v.domain_label}: ${v.status} (${Math.round(v.score*100)}%)</span>`
      ).join('');
      document.getElementById('diagnostic-result-container').innerHTML = `
        <div class="disclaimer"><strong>Diagnostic Summary:</strong> ${d.summary_text}</div>
        <div style="margin:0.5rem 0;">${domainBadges}</div>
        <div class="subtitle"><strong>Recommended Entry Depth:</strong> <code>${d.recommended_depth}</code> • <strong>Start Lesson:</strong> <code>${d.recommended_start_lesson_id}</code></div>
      `;
      const depthSel = document.getElementById('explanation-depth-select');
      if (depthSel && d.recommended_depth) depthSel.value = d.recommended_depth;
    }

    async function refreshProgress() {
      if (!currentCurriculum) return;
      const lid = encodeURIComponent(getLearnerId());
      const cid = encodeURIComponent(currentCurriculum.curriculum_id);
      const resp = await fetch(`/api/v1/curricula/${cid}/progress?learner_id=${lid}`, { headers: authHeaders() });
      const data = await resp.json();
      const progress = data.progress || (data.data && data.data.progress);
      if (!progress) return;
      currentProgressMap = {};
      for (const lp of progress.lesson_progress) currentProgressMap[lp.lesson_id] = lp;
      const rec = progress.next_recommendation;
      const banner = document.getElementById('recommendation-banner');
      if (rec && rec.recommended_lesson_id) {
        banner.innerHTML = `<strong>Next Recommendation (${rec.recommendation_type}):</strong> <code>${rec.recommended_lesson_title}</code> — ${rec.rationale} <button class="secondary" style="margin-left:0.5rem;" onclick="openLesson('${rec.recommended_lesson_id}')">Open Recommended Lesson</button>`;
      } else if (rec) {
        banner.innerHTML = `<strong>Curriculum Complete:</strong> ${rec.rationale}`;
      }
      const gaps = progress.active_knowledge_gaps || [];
      document.getElementById('progress-metrics').innerHTML = `
        <div><strong>Breakdown:</strong> Completed <strong>${progress.completed_count}</strong>/${progress.total_lessons} • Practicing <strong>${progress.practicing_count}</strong> • In Progress <strong>${progress.in_progress_count}</strong></div>
        <div><strong>Objectives Demonstrated:</strong> ${progress.total_demonstrated_objectives}/${progress.total_curriculum_objectives} • <strong>Gaps:</strong> ${gaps.slice(0, 3).join(' • ') || 'None'}</div>
      `;
      renderCurriculumSidebar();
    }

    function renderCurriculumSidebar() {
      if (!currentCurriculum) return;
      const container = document.getElementById('curriculum-tracks-list');
      const stages = currentCurriculum.stages || currentCurriculum.tracks || [];
      let html = '';
      const prereqEdges = [];
      for (const stage of stages) {
        html += `<div style="margin-bottom:0.75rem;"><strong>${stage.title}</strong>`;
        for (const lesson of (stage.lessons || [])) {
          const prog = currentProgressMap[lesson.lesson_id];
          const status = prog ? prog.status : 'NOT_STARTED';
          const activeCls = lesson.lesson_id === currentLessonId ? 'active' : '';
          html += `
            <div class="lesson-item ${activeCls}" onclick="openLesson('${lesson.lesson_id}')">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:0.4rem;">
                <span>${lesson.title}</span><span class="badge ${status}">${status}</span>
              </div>
              <div class="subtitle">${lesson.lesson_id}</div>
            </div>
          `;
          for (const prereq of (lesson.prerequisites || [])) prereqEdges.push({from: prereq, to: lesson.concept_id});
        }
        html += `</div>`;
      }
      container.innerHTML = html;
      document.getElementById('prerequisite-graph-view').innerHTML = prereqEdges.map(e => `<div class="prereq-edge">${e.from} &rarr; ${e.to}</div>`).join('');
    }

    async function openLesson(lessonId) {
      if (!currentCurriculum) return;
      currentLessonId = lessonId;
      const cid = encodeURIComponent(currentCurriculum.curriculum_id);
      const lid = encodeURIComponent(lessonId);
      const learnerId = getLearnerId();
      await fetch(`/api/v1/curricula/${cid}/lessons/${lid}/open`, {
        method: 'POST', headers: authHeaders({'Content-Type': 'application/json'}), body: JSON.stringify({ learner_id: learnerId })
      });
      const resp = await fetch(`/api/v1/curricula/${cid}/lessons/${lid}?learner_id=${encodeURIComponent(learnerId)}`, { headers: authHeaders() });
      const detail = await resp.json();
      if (!detail || !detail.lesson) return;
      const lesson = detail.lesson;
      const progress = detail.progress;
      currentExercises = detail.exercises || [];
      const citationsHtml = (lesson.source_citations || []).map(c =>
        `<div class="citation-chip"><code>${c.citation_id}</code> [${c.evidence_tier}] <strong>${c.title}</strong> (${c.source_id} / ${c.resource_id}${c.chunk_id ? ' / ' + c.chunk_id : ''})</div>`
      ).join('');
      document.getElementById('lesson-detail-container').innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
          <h3 style="margin:0;border:none;">${lesson.title}</h3>
          <span class="badge ${progress.status}">${progress.status}</span>
        </div>
        <p>${lesson.explanation}</p>
        <div class="grid-2">
          <div><strong>Learning Objectives:</strong><ul>${(lesson.learning_objectives || []).map(o => `<li>${o}</li>`).join('')}</ul></div>
          <div><strong>Prerequisites:</strong><ul>${(lesson.prerequisite_lesson_ids || []).map(p => `<li><code>${p}</code></li>`).join('') || '<li>Foundational entry point</li>'}</ul></div>
        </div>
        <div style="margin-top:0.5rem;"><strong>Source Evidence Citations:</strong>${citationsHtml}</div>
      `;

      const mp = detail.mathematical_perspectives;
      if (mp) {
        const worked = mp.worked_numerical_example || {};
        document.getElementById('lesson-math-perspectives-container').innerHTML = `
          <div class="card" style="background:var(--bg-surface-alt);">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
              <h3 style="margin:0;border:none;">Mathematical Perspectives &amp; Visual Structure</h3>
              <button class="secondary" onclick="launchLabPreset('${mp.recommended_lab_preset}')">Open in Learning Lab (${mp.recommended_lab_preset})</button>
            </div>
            <div style="margin:0.7rem 0;">${mp.svg_diagram || ''}</div>
            <div class="stat-box" style="margin-bottom:0.7rem;">
              <strong>Worked Example: ${worked.title || ''}</strong>
              <div class="subtitle">Inputs: <code>${worked.inputs || ''}</code></div>
              <div class="subtitle">Forward: <code>${worked.forward || ''}</code></div>
              <div class="subtitle">Backward: <code>${worked.backward || ''}</code></div>
            </div>
            <div class="grid-3">${(mp.perspectives || []).map(p => `
              <div class="stat-box"><strong>${p.perspective}</strong><div class="subtitle"><code>${p.formulation}</code></div><div class="subtitle">${p.insight}</div></div>
            `).join('')}</div>
          </div>
        `;
      }

      document.getElementById('exercise-select').innerHTML = currentExercises.map(ex => `<option value="${ex.exercise_id}">[${ex.category.toUpperCase()}] ${ex.title}</option>`).join('');
      renderSelectedExercise();
      await refreshProgress();
    }

    function launchLabPreset(presetId) {
      switchView('LAB').then(() => {
        const sel = document.getElementById('lab-preset-select');
        if (sel && presetId) { sel.value = presetId; renderLabParameterForm(); }
      });
    }

    function renderSelectedExercise() {
      const exId = document.getElementById('exercise-select').value;
      const ex = currentExercises.find(e => e.exercise_id === exId) || currentExercises[0];
      const box = document.getElementById('exercise-prompt-box');
      if (!ex) { box.innerHTML = '<p class="subtitle">Open a lesson to view exercises.</p>'; return; }
      const rubricHtml = (ex.rubric || []).map(r => `<li><strong>${r.description}</strong> — concepts: <code>${(r.required_concepts || []).join(', ')}</code></li>`).join('');
      box.innerHTML = `<div><span class="badge">${ex.category}</span> <strong>${ex.prompt}</strong></div><ul>${rubricHtml}</ul>`;
    }

    async function askTeachingAgent() {
      if (!currentCurriculum || !currentLessonId) return;
      const question = document.getElementById('teach-question-input').value.trim() || 'Explain this lesson clearly.';
      const depth = document.getElementById('explanation-depth-select').value;
      const resp = await fetch(`/api/v1/curricula/${encodeURIComponent(currentCurriculum.curriculum_id)}/lessons/${encodeURIComponent(currentLessonId)}/teach`, {
        method: 'POST',
        headers: authHeaders({'Content-Type': 'application/json'}),
        body: JSON.stringify({ learner_id: getLearnerId(), learner_question: question, explanation_depth: depth })
      });
      const payload = await resp.json();
      const t = payload.teaching_response;
      if (!t) return;
      const aiMeta = t.ai_provider_metadata || {};
      document.getElementById('teaching-response-container').innerHTML = `
        <div><span class="badge COMPLETED">${t.status}</span> <span class="badge">Provider: ${aiMeta.provider_name || 'retrieval_only'}</span></div>
        <pre>${t.core_explanation}</pre>
        ${t.ai_reasoning_notes ? `<div class="citation-chip"><strong>AI Reasoning Notes (GENERATED_INTERPRETATION):</strong> ${t.ai_reasoning_notes}</div>` : ''}
        <strong>Examples &amp; Analogies:</strong><ul>${(t.examples_and_analogies || []).map(x => `<li>${x}</li>`).join('')}</ul>
        <strong>Socratic Questions:</strong><ul>${(t.socratic_questions || []).map(q => `<li>${q}</li>`).join('')}</ul>
        <p class="subtitle"><strong>Limits:</strong> ${t.uncertainty_and_limits || ''}</p>
      `;
      await refreshProgress();
    }

    async function submitAssessment() {
      if (!currentCurriculum || !currentLessonId) return;
      const exId = document.getElementById('exercise-select').value;
      const answer = document.getElementById('assessment-answer-input').value;
      const resp = await fetch(`/api/v1/curricula/${encodeURIComponent(currentCurriculum.curriculum_id)}/lessons/${encodeURIComponent(currentLessonId)}/assess`, {
        method: 'POST',
        headers: authHeaders({'Content-Type': 'application/json'}),
        body: JSON.stringify({ learner_id: getLearnerId(), exercise_id: exId, submitted_answer: answer })
      });
      const payload = await resp.json();
      const box = document.getElementById('assessment-result-container');
      const ev = payload.evaluation;
      if (!ev) {
        box.innerHTML = `<div class="error-banner">${payload.detail || 'Submission error'}</div>`;
        return;
      }
      box.innerHTML = `
        <div><strong>Score:</strong> ${(ev.score * 100).toFixed(0)}% (${ev.score_band}) <span class="badge ${ev.passed ? 'COMPLETED' : 'PRACTICING'}">${ev.passed ? 'Objective Demonstrated' : 'Needs Practice'}</span></div>
        <div class="subtitle">Correctness: <code>${ev.answer_correctness}</code> • Explanation: <code>${ev.explanation_quality}</code> • Reasoning: <code>${ev.reasoning_quality}</code> • Full Mastery: <code>${ev.demonstrated_mastery}</code></div>
        <p>${ev.deterministic_feedback}</p>
        ${ev.optional_llm_feedback ? `<div class="citation-chip"><strong>Advisory Reasoning Critique:</strong> ${ev.optional_llm_feedback}</div>` : ''}
        ${(ev.detected_misconceptions || []).length ? `<div class="error-banner"><strong>Misconceptions:</strong> ${ev.detected_misconceptions.map(m => m.explanation).join(' | ')}</div>` : ''}
        <div class="disclaimer">${ev.mastery_disclaimer}</div>
      `;
      await refreshProgress();
    }

    async function loadResearchControlPlaneAndSyllabus() {
      const [cpResp, sylResp] = await Promise.all([
        fetch('/api/v1/platform/sources-control-plane'),
        fetch('/api/v1/platform/syllabus-coverage')
      ]);
      const cpData = await cpResp.json();
      const sylData = await sylResp.json();
      document.getElementById('control-plane-stages-bar').innerHTML = (cpData.ingestion_pipeline_stages || []).map(s =>
        `<div class="pipeline-stage-pill"><strong>${s.title || s.stage_id}</strong> (${s.live_metric_value || 0})</div>`
      ).join('');
      document.getElementById('control-plane-sources-table').innerHTML = `
        <table class="data-table"><thead><tr><th>Source</th><th>Role</th><th>Status</th><th>Indexed</th><th>Policy</th></tr></thead><tbody>
        ${(cpData.canonical_sources || []).map(s => `
          <tr><td><code>${s.source_id}</code><br/><strong>${s.name}</strong></td><td>${s.pedagogical_role || ''}</td>
          <td><span class="badge ${s.allowed_for_foundational_teaching === false ? 'DISCOVERY_ONLY' : 'ACTIVE'}">${s.governance_status}</span></td>
          <td>${s.extracted_resource_count || 0} docs / ${s.active_chunk_count || 0} chunks</td>
          <td>${s.allowed_for_foundational_teaching ? 'Primary Permitted' : 'Discovery Radar Only'}</td></tr>
        `).join('')}</tbody></table>
      `;
      document.getElementById('syllabus-coverage-container').innerHTML = `
        <table class="data-table"><thead><tr><th>Domain</th><th>Chunks</th><th>Readiness</th></tr></thead><tbody>
        ${(sylData.domains || []).map(d => `
          <tr><td><strong>${d.title}</strong></td><td>${d.extracted_document_count} docs / ${d.active_chunk_count} chunks</td>
          <td><span class="badge ${d.readiness_status === 'PRIMARY_CHUNK_BACKED' ? 'COMPLETED' : 'PRACTICING'}">${d.readiness_status}</span></td></tr>
        `).join('')}</tbody></table>
      `;
      await searchSemanticChunks();
    }

    async function searchSemanticChunks() {
      const q = document.getElementById('research-search-input').value.trim() || 'backpropagation';
      const resp = await fetch('/api/v1/search/semantic', {
        method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ query: q, top_k: 4 })
      });
      const data = await resp.json();
      const box = document.getElementById('research-search-results');
      const items = data.results || [];
      if (!items.length) { box.innerHTML = '<p class="subtitle">No chunks retrieved.</p>'; return; }
      box.innerHTML = items.map(it => `
        <div class="citation-chip">
          <strong>${it.title}</strong> (<code>${it.chunk_id}</code> • ${it.source_id} • <span class="badge">${it.epistemic_layer}</span> • ${it.permits_full_text_storage ? 'Full-Text' : 'Metadata/Abstract Only'})
          <div class="subtitle">${(it.chunk_text || '').slice(0, 220)}...</div>
        </div>
      `).join('');
    }

    async function searchResearchLibrary() {
      const q = document.getElementById('research-search-input').value.trim() || 'attention';
      const resp = await fetch(`/api/v1/search?q=${encodeURIComponent(q)}&limit=6`);
      const data = await resp.json();
      document.getElementById('research-search-results').innerHTML = (data.items || []).map(item => `
        <div class="citation-chip">
          <strong>${item.title}</strong> (<code>${item.resource_id}</code> • <code>${item.source_id}</code> • ${item.permits_full_text_storage ? 'Open Full-Text' : 'Metadata Only'})
          <div class="subtitle">${item.abstract_or_description || 'Verified catalog metadata record (no full-text body stored).'}</div>
        </div>
      `).join('') || '<p class="subtitle">No matching resources found.</p>';
    }

    async function loadAgentsAndRuns() {
      const [provResp, agResp, runsResp] = await Promise.all([
        fetch('/api/v1/system/providers'),
        fetch('/api/v1/agents?include_platform_intelligence=true'),
        fetch('/api/v1/platform/runs?limit=15')
      ]);
      const prov = await provResp.json();
      const ag = await agResp.json();
      const runs = await runsResp.json();
      document.getElementById('provider-health-grid').innerHTML = Object.entries(prov.roles || {}).map(([role, info]) => `
        <div class="stat-box"><strong>${role.toUpperCase()}</strong>
        <div class="subtitle">Provider: <code>${info.provider}</code> • Model: <code>${info.model}</code></div>
        <span class="badge ${info.configured ? 'ACTIVE' : 'PRACTICING'}">${info.configured ? 'Configured' : 'Fallback Mode'}</span></div>
      `).join('');
      document.getElementById('agents-catalog-grid').innerHTML = (ag.agents || []).map(a => `
        <div class="stat-box"><strong>${a.display_name}</strong> <span class="badge ACTIVE">${a.capability}</span>
        <p class="subtitle">${a.responsibility || a.purpose || ''}</p></div>
      `).join('');
      document.getElementById('workflow-runs-container').innerHTML = (runs.runs || []).length
        ? `<table class="data-table"><thead><tr><th>Run ID</th><th>Capability</th><th>Status</th><th>Updated</th></tr></thead><tbody>${runs.runs.map(r => `<tr><td><code>${r.run_id}</code></td><td>${r.capability || r.workflow_name}</td><td><span class="badge COMPLETED">${r.status}</span></td><td class="subtitle">${r.updated_at || r.created_at || ''}</td></tr>`).join('')}</tbody></table>`
        : '<p class="subtitle">No workflow runs recorded yet.</p>';
    }

    async function loadLabView() {
      const [preResp, histResp, sylResp] = await Promise.all([
        fetch('/api/v1/lab/presets'),
        fetch(`/api/v1/lab/history?learner_id=${encodeURIComponent(getLearnerId())}&limit=5`, { headers: authHeaders() }),
        fetch('/api/v1/platform/syllabus-coverage')
      ]);
      const preData = await preResp.json();
      const histData = await histResp.json();
      const sylData = await sylResp.json();
      labPresets = preData.presets || [];
      const sel = document.getElementById('lab-preset-select');
      if (sel && !sel.options.length) {
        sel.innerHTML = labPresets.map(p => `<option value="${p.preset_id}">${p.title}</option>`).join('');
      }
      renderLabParameterForm();
      document.getElementById('lab-history-list').innerHTML = (histData.experiments || []).map(e =>
        `<div class="citation-chip"><code>${e.experiment_id}</code> <strong>${e.preset_id}</strong> — ${e.result.observation || ''}</div>`
      ).join('') || '<p class="subtitle">No experiments run yet.</p>';
      document.getElementById('lab-domains-list').innerHTML = (sylData.domains || []).slice(0, 4).map(d =>
        `<div class="stat-box" style="margin-bottom:0.5rem;"><strong>${d.order}. ${d.title}</strong> <span class="badge">${d.readiness_status}</span><div class="subtitle">${d.description}</div></div>`
      ).join('');
    }

    function renderLabParameterForm() {
      const pid = document.getElementById('lab-preset-select').value;
      const preset = labPresets.find(p => p.preset_id === pid) || labPresets[0];
      const box = document.getElementById('lab-params-form');
      if (!preset || !box) return;
      const defaults = preset.default_parameters || {};
      box.innerHTML = `<p class="subtitle">${preset.description}</p>` + Object.entries(defaults).map(([k, v]) => `
        <label for="lab-param-${k}">${k}</label>
        <input id="lab-param-${k}" type="${typeof v === 'number' ? 'number' : 'text'}" step="any" value="${v}" />
      `).join('');
    }

    async function runLabExperiment() {
      const pid = document.getElementById('lab-preset-select').value;
      const preset = labPresets.find(p => p.preset_id === pid) || labPresets[0];
      const parameters = {};
      for (const [k, v] of Object.entries((preset && preset.default_parameters) || {})) {
        const el = document.getElementById('lab-param-' + k);
        if (el) parameters[k] = typeof v === 'number' ? Number(el.value) : el.value;
      }
      const resp = await fetch('/api/v1/lab/run', {
        method: 'POST',
        headers: authHeaders({'Content-Type': 'application/json'}),
        body: JSON.stringify({ learner_id: getLearnerId(), preset_id: pid, parameters, lesson_id: currentLessonId })
      });
      const data = await resp.json();
      const resBox = document.getElementById('lab-result-container');
      const chartBox = document.getElementById('lab-chart-container');
      if (!resp.ok || !data.experiment) {
        resBox.innerHTML = `<div class="error-banner">${data.detail || 'Lab execution failed'}</div>`;
        return;
      }
      const res = data.experiment.result;
      resBox.innerHTML = `<div class="disclaimer"><strong>Observation:</strong> ${res.observation || ''}</div><pre>${JSON.stringify(res, null, 2)}</pre>`;
      const pts = res.trajectory || res.plot_series || [];
      if (pts.length > 1) {
        const ys = pts.map(p => Number(p.loss !== undefined ? p.loss : (p.mse_loss !== undefined ? p.mse_loss : p.activation)));
        const maxY = Math.max(...ys, 0.01);
        const minY = Math.min(...ys, 0.0);
        const span = Math.max(0.01, maxY - minY);
        const coords = ys.map((y, idx) => `${(20 + (idx / (ys.length - 1)) * 380).toFixed(1)},${(120 - ((y - minY) / span) * 95).toFixed(1)}`).join(' ');
        chartBox.innerHTML = `<svg viewBox="0 0 420 140" width="100%" height="140" role="img" aria-label="Lab metric plot"><rect x="2" y="2" width="416" height="136" rx="6" fill="none" stroke="currentColor" stroke-opacity="0.25"/><polyline fill="none" stroke="#C84B31" stroke-width="2.5" points="${coords}"/><text x="20" y="18" font-size="11" fill="currentColor">max=${maxY.toFixed(3)}</text><text x="20" y="132" font-size="11" fill="currentColor">min=${minY.toFixed(3)}</text></svg>`;
      } else {
        chartBox.innerHTML = '';
      }
      loadLabView();
    }

    function askPresetPlatformQuestion(questionText) {
      document.getElementById('platform-intel-question-input').value = questionText;
      askPlatformIntelligence();
    }

    async function askPlatformIntelligence() {
      const q = document.getElementById('platform-intel-question-input').value.trim();
      const box = document.getElementById('platform-intel-response-box');
      const resp = await fetch('/api/v1/platform/intelligence/ask', {
        method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ question: q })
      });
      const data = await resp.json();
      if (!resp.ok) { box.innerHTML = `<div class="error-banner">${data.detail || 'Rejected'}</div>`; return; }
      const intel = data.intelligence_response || data;
      box.innerHTML = `<div class="card" style="background:var(--bg-surface-alt);"><strong>Summary:</strong> ${intel.executive_summary || ''}<pre>${JSON.stringify(intel.measured_facts || [], null, 2)}</pre></div>`;
    }

    async function loadPlatformContextSnapshot() {
      const resp = await fetch('/api/v1/platform/context');
      const snap = await resp.json();
      document.getElementById('platform-context-snapshot-box').innerHTML = `<pre>${JSON.stringify(snap.knowledge_store || snap, null, 2)}</pre>`;
    }

    async function bootstrapApp() {
      updateThemeToggleLabel();
      try {
        const savedLearner = localStorage.getItem('ai_learning_learner_id');
        if (savedLearner) document.getElementById('learner-id-input').value = savedLearner;
      } catch (e) {}
      await loadHomeDashboard();
      try {
        const lid = getLearnerId();
        const dashResp = await fetch(`/api/v1/learners/${encodeURIComponent(lid)}/dashboard`, { headers: authHeaders() });
        const dash = await dashResp.json();
        if (dash.active_curriculum_id) {
          const cResp = await fetch(`/api/v1/curricula/${encodeURIComponent(dash.active_curriculum_id)}`);
          const cData = await cResp.json();
          if (cData.curriculum) {
            currentCurriculum = cData.curriculum;
            document.getElementById('active-curriculum-badge').textContent = 'Curriculum: ' + currentCurriculum.curriculum_id;
            await refreshProgress();
            renderCurriculumSidebar();
          }
        }
      } catch (e) {}
    }

    bootstrapApp();
  </script>
</body>
</html>
"""
