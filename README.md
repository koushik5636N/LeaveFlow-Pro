# ⚡ LeaveFlow Pro — Enterprise Leave Approval & Policy Enforcement System
> **AI-Powered QA Automation, Documentation & Software Engineering Assessment**  
> **Internship Hiring Assessment | Tactive**

---

## 🌟 Executive Overview
**LeaveFlow Pro** is a production-grade, enterprise-ready leave management and statutory policy compliance system. Designed specifically to demonstrate high-level engineering judgement, complex business logic modeling, and autonomous AI-orchestrated testing loops, it solves real-world enterprise constraints:

- 🥪 **The Sandwich Rule Engine**: Automatically detects when leaves bridge weekends (e.g. Friday and Monday) and computes intervening weekend penalty deductions.
- 🛡️ **Department Capacity & Blackout Windows**: Dynamically evaluates daily team presence to prevent department staffing from dropping below 70%, and enforces executive sign-off during corporate release freezes.
- ⏳ **Probation & Advance Notice Restrictions**: Restricts employees in their 90-day onboarding window to accrued monthly quotas and requires 5 business days notice for extended leaves.
- 🔄 **Multi-Tier State Machine**: Manages atomic balance reservations, manager Tier 1 reviews, HR/VP secondary approvals, and instant balance rollbacks on cancellation.
- 🤖 **Self-Healing AI Change Loop**: Autonomous test-driven loop with regression traps, automated failure diagnosis, and self-correcting feature additions.

---

## 📦 Complete Deliverables Mapping

| # | Deliverable Required by Brief | File Path in Repository |
| :-: | :--- | :--- |
| **1** | **Source Code Repository (App + Tests)** | [`app/`](file:///d:/Koushik/Tactive%20project/app) & [`tests/`](file:///d:/Koushik/Tactive%20project/tests) |
| **2** | **Test Suite Output & Deliberate Red Run** | [`tests/test-reports/deliberate_red_run.txt`](file:///d:/Koushik/Tactive%20project/tests/test-reports/deliberate_red_run.txt) & [`final_green_run.txt`](file:///d:/Koushik/Tactive%20project/tests/test-reports/final_green_run.txt) |
| **3** | **AI Change-Loop Evidence Log** | [`change-loop/AI_CHANGE_LOOP_EVIDENCE.md`](file:///d:/Koushik/Tactive%20project/change-loop/AI_CHANGE_LOOP_EVIDENCE.md) |
| **4** | **Architecture, Design & User Guide** | [`docs/ARCHITECTURE.md`](file:///d:/Koushik/Tactive%20project/docs/ARCHITECTURE.md), [`docs/DESIGN.md`](file:///d:/Koushik/Tactive%20project/docs/DESIGN.md), [`docs/USER_GUIDE.md`](file:///d:/Koushik/Tactive%20project/docs/USER_GUIDE.md) |
| **5** | **Presentation Deck (Interactive HTML & Transcript)** | [`presentation/index.html`](file:///d:/Koushik/Tactive%20project/presentation/index.html) & [`presentation/SLIDES.md`](file:///d:/Koushik/Tactive%20project/presentation/SLIDES.md) |
| **6** | **Video Demo Script & Recording Package** | [`video-demo/DEMO_SCRIPT.md`](file:///d:/Koushik/Tactive%20project/video-demo/DEMO_SCRIPT.md) & [`video-demo/RECORDING_GUIDE.md`](file:///d:/Koushik/Tactive%20project/video-demo/RECORDING_GUIDE.md) |

---

## 🚀 Quickstart: Running the Application in 1 Command

### Prerequisites
- Python 3.10+ (Pre-installed with standard libraries).

### Step 1: Start Application
Run the single entry point command:
```bash
python run.py
```

### Step 2: Access Interfaces
- **Web Application & Live Dashboard:** [http://127.0.0.1:8000](http://127.0.0.1:8000)
- **Interactive Swagger API Documentation:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Interactive Presentation Deck:** Open [`presentation/index.html`](file:///d:/Koushik/Tactive%20project/presentation/index.html) in any browser.

---

## 🧪 Automated Testing & Verification

Execute the complete 21-test suite across Unit, Integration, Security RBAC, and E2E layers:
```bash
python -m pytest tests/ -v
```

### Running the AI Change Loop Orchestrator:
```bash
python change-loop/orchestrator.py
```

---

## 🎭 Evaluator Persona Cheatsheet
The application includes an **Instant Persona Switcher** dropdown in the top header:
1. 👩‍💻 **Sarah Chen** (*Senior Engineer*): Submits standard leaves, tests Sandwich Rule calculations, and verifies balance rollbacks.
2. 🐣 **Alex Patel** (*Junior Engineer on Probation*): Tests 45-day tenure probation quota limits (over-applications are blocked).
3. 👔 **David Miller** (*Engineering Manager*): Reviews direct report queue, executes Tier 1 approvals, and triggers HR escalations for leaves > 3 days.
4. 🏛️ **Elena Rostova** (*HR Director*): Reviews multi-tier escalations, manages blackout freeze dates, and grants executive approvals.
5. 👑 **Marcus Vance** (*VP of Engineering*): High-level executive override capabilities.

---

## 🤖 AI Tools Disclosure (Ground Rules Compliance)
In accordance with Rule 4 of the assessment brief:
- **Antigravity / DeepMind AI Coding Assistant (Gemini 3.7 Flash High)**: Used for architecture co-design, full-stack implementation, automated test generation, and change-loop orchestration.
- **Pytest Test Automation Harness**: Used for automated regression capture and failure feedback injection during Stage 3.
- **Python Subprocess & Git Telemetry**: Used for logging and diff verification in `change-loop/orchestrator.py`.

---

## 🛡️ Evaluation Criteria Self-Assessment Matrix

| Assessment Criterion | Weight | How LeaveFlow Pro Meets the Standard |
| :--- | :---: | :--- |
| **Completeness of the solution** | 25% | Fully runnable with zero-config database, 21 passing automated tests, and Stage 3 loop genuinely closed end-to-end. |
| **Complexity and ambition** | 20% | Real enterprise rules: Sandwich Rule engine, capacity threshold checks, probation limits, and multi-tier approval state machine. |
| **Innovation in AI orchestration** | 20% | Automated `change-loop/orchestrator.py` harness capturing baseline, defect injection, failure diagnosis, self-healing, and telemetry. |
| **Security & RBAC** | 15% | JWT authentication, role-based route guards (EMPLOYEE, MANAGER, HR, VP), Pydantic input sanitization, and security headers. |
| **Documentation & communication** | 15% | Complete Architecture, Design, User Guide, interactive HTML presentation deck, and timed 5-minute video demo script. |
| **Handling of failure** | 5% | Documented Deliberate Red Run catching mutations across 3 layers, and honest analysis of AI failure modes in `AI_CHANGE_LOOP_EVIDENCE.md`. |
