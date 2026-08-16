# LeaveFlow Pro — Presentation Slide Transcript & Speaker Notes
**Assessment Submission:** AI-Powered QA Automation, Documentation & Software Engineering Assessment | Tactive  

---

## Slide 1: Title & Overview
**Headline:** LeaveFlow Pro — Enterprise Leave Approval & Policy Enforcement Engine  
**Subtitle:** AI-Powered Software Engineering, QA Automation, and Self-Healing Change Loop  
**Speaker Notes:**  
> *"Good morning. Today I am presenting LeaveFlow Pro, a production-grade enterprise leave approval and compliance workflow system. Instead of building a generic CRUD application, we tackled a problem with genuine enterprise complexity: statutory sandwich rules, team capacity buffers, probation constraints, and multi-tier approval state machines. Furthermore, we implemented an autonomous AI change loop that detects regressions, diagnoses failure stack traces, and self-heals code until all test suites pass."*

---

## Slide 2: Problem Domain & Enterprise Business Rules
**Headline:** Beyond Basic CRUD: Real Enterprise Complexity  
**Key Points:**
- **The Sandwich Rule Engine:** Detects when employee leaves bridge weekends (e.g. Friday and Monday) and automatically accounts for intervening weekend days.
- **Department Capacity & Minimum Thresholds:** Dynamically calculates daily team presence, preventing department staffing from dropping below a 70% threshold.
- **Probation Restrictions:** Restricts new hires (<90 days tenure) from exceeding their accrued monthly allowances.
- **Multi-Tier Approval State Machine:** Automatically routes requests $\le 3$ days to direct managers, and escalates requests $> 3$ days or during code freeze blackout periods to HR Directors and VPs.
**Speaker Notes:**  
> *"When building LeaveFlow Pro, our priority was engineering depth over superficial feature breadth. Every rule—from sandwich penalties to 5-day advance notice checks—is implemented in a decoupled, pure policy engine with deterministic test coverage."*

---

## Slide 3: Technical Architecture & Security
**Headline:** Robust, Portable Full-Stack Architecture  
**Key Points:**
- **Backend:** FastAPI (Python 3.11+) with Pydantic v2 validation and SQLite in WAL mode for zero-setup, one-command execution.
- **Frontend:** Responsive SPA with dark glassmorphism, live calculation simulator, and instant demo persona switcher.
- **Security & RBAC:** Cryptographic JWT token issuance, role-based endpoint guards (EMPLOYEE, MANAGER, HR, VP), and production HTTP security headers (`nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection`).
- **Auditability:** Immutable sequential audit trail tracking all workflow submissions, manager comments, and balance rollbacks.

---

## Slide 4: Testing & The Deliberate Red Run
**Headline:** High-Confidence Multi-Layered Test Automation  
**Key Points:**
- **21 Automated Tests:** Unit tests for policy calculations, integration tests for multi-tier API state transitions, and E2E multi-user journey simulations.
- **The Deliberate Red Run:** To prove our suite is capable of catching real regressions, we injected a deliberate fault disabling the Sandwich Rule. The test suite trapped the defect instantly across 3 separate architecture layers in 0.71 seconds.
- **Final Green Run:** 100% test pass rate with sub-second execution.

---

## Slide 5: The Stage 3 AI Change Loop
**Headline:** Autonomous AI Change Loop & Self-Healing Telemetry  
**Key Points:**
- **New Feature Request:** Emergency Same-Day Sick Leave Fast-Track with a 72-hour retrospective medical certificate upload window.
- **Attempt 1 (Trapped Bug):** AI initially over-generalized the exception, waiving certificate checks for non-emergency leaves. Pytest trapped the regression immediately.
- **Attempt 2 (Self-Healing):** The failure diagnostic was fed back to the AI prompt; the AI patched the logic to strictly scope the grace window to emergency requests. All 21 tests passed green.
- **Evidence:** Full prompts, diffs, and diagnostics logged in `change-loop/AI_CHANGE_LOOP_EVIDENCE.md`.

---

## Slide 6: Summary & Live Defense Readiness
**Headline:** Ready for Live Code Walkthrough  
**Key Points:**
- All 6 assessment deliverables completed and verified.
- 1-command startup via `python run.py`.
- Clear, honest engineering diagnosis of AI orchestration failure modes and self-healing resilience.
