# LeaveFlow Pro — Architecture Document
**System:** Enterprise Leave Management, Policy Enforcement & Multi-Tier Workflow Engine  
**Version:** 1.0.0  
**Author:** AI & Software Engineering Team  

---

## 1. Executive Summary & Architectural Goals
**LeaveFlow Pro** is designed to solve real-world corporate leave management challenges: complex statutory calculations (Sandwich Rules, weekend bridge deductions), departmental capacity preservation, probation constraints, and multi-tier approval escalations with non-repudiation audit trails.

### Core Architectural Principles
- **Zero-Friction Portability**: Runs standalone out of the box with zero external database dependencies (using WAL-mode SQLite with foreign key enforcement).
- **Deterministic Policy Verification**: Policy calculation logic is completely decoupled into a pure domain engine with 100% test coverage.
- **Fail-Safe Multi-Tier Workflows**: Atomic balance mutations with guaranteed rollback on rejection or cancellation.
- **Defense in Depth**: JWT cryptographic signing, Role-Based Access Control (RBAC), strict input validation schemas (Pydantic), and production HTTP security headers.

---

## 2. High-Level System Architecture

```mermaid
graph TD
    Client[Modern Web Client SPA<br/>HTML5 / Responsive CSS / JS Engine]
    
    subgraph FastAPI Backend Application
        Gateway[Security & CORS Middleware<br/>Rate Limiter & Security Headers]
        AuthRouter[Auth & Persona Switcher<br/>/api/auth]
        LeaveRouter[Leave & Simulator API<br/>/api/leaves]
        PolicyRouter[Policy Config & Schedule<br/>/api/policies]
        AuditRouter[Audit Trail API<br/>/api/audit]
        
        PolicyEngine[Enterprise Policy Engine<br/>Sandwich Rule / Capacity / Probation]
        WorkflowService[Multi-Tier Workflow State Machine<br/>Approvals / Balance Rollback]
        AuditService[Immutable Audit Logger]
    end
    
    subgraph Data Tier
        DB[(SQLite WAL Database<br/>Users, Balances, Requests, Audit Logs)]
    end

    Client -->|REST JSON + JWT Bearer| Gateway
    Gateway --> AuthRouter
    Gateway --> LeaveRouter
    Gateway --> PolicyRouter
    Gateway --> AuditRouter
    
    LeaveRouter --> PolicyEngine
    LeaveRouter --> WorkflowService
    WorkflowService --> PolicyEngine
    WorkflowService --> AuditService
    WorkflowService --> DB
    AuthRouter --> DB
    PolicyRouter --> DB
    AuditRouter --> DB
```

---

## 3. Technology Stack Justification

| Layer / Technology | Choice | Rationale & Tradeoffs |
| :--- | :--- | :--- |
| **Backend Framework** | **FastAPI (Python 3.11+)** | High-performance asynchronous REST framework with native OpenAPI schema generation and runtime Pydantic validation. Eliminates boilerplate while enforcing strict typing. |
| **Data Validation** | **Pydantic v2** | Ultra-fast validation using Rust core. Enforces boundary conditions (e.g. chronological date ranges, string sanitization, enum constraints). |
| **Database & Persistence** | **SQLite (WAL Mode)** | Self-contained, zero-configuration database that runs on any machine with zero external service setup. Write-Ahead Logging (WAL) ensures fast concurrent reads and writes. |
| **Authentication & RBAC** | **PyJWT (HS256) + PBKDF2** | Stateless, industry-standard Bearer token authentication. Cryptographic role verification prevents privilege escalation across employee/manager/HR tiers. |
| **Frontend Architecture** | **Vanilla ES6+ & Custom CSS Tokens** | Zero build step required (instant page loads, zero npm compile friction), high visual fidelity, glassmorphic dark theme, responsive grid, and live reactive DOM manipulation. |
| **Test Automation** | **Pytest + Starlette TestClient** | Sub-second test execution across 21 unit, integration, and E2E workflow tests. Enables instant feedback loops during AI changes. |

---

## 4. Multi-Tier Workflow State Machine

```mermaid
stateDiagram-v2
    [*] --> DRAFT: User Initiates Request
    DRAFT --> PENDING_MANAGER: User Submits (Balance Reserved)
    
    state PENDING_MANAGER {
        [*] --> Evaluating
        Evaluating --> SingleTier: Duration <= 3d & Normal
        Evaluating --> MultiTier: Duration > 3d or Blackout or Capacity Alert
    }
    
    SingleTier --> APPROVED: Manager Approves
    SingleTier --> REJECTED: Manager Rejects (Balance Restored)
    
    MultiTier --> PENDING_HR: Manager Approves (Tier 1 Passed)
    MultiTier --> REJECTED: Manager Rejects (Balance Restored)
    
    PENDING_HR --> APPROVED: HR/VP Final Sign-Off
    PENDING_HR --> REJECTED: HR/VP Rejection (Balance Restored)
    
    APPROVED --> CANCELLED: Requester/HR Cancels (Balance Restored)
    PENDING_MANAGER --> CANCELLED: Requester Cancels (Balance Restored)
    PENDING_HR --> CANCELLED: Requester Cancels (Balance Restored)
    
    APPROVED --> [*]
    REJECTED --> [*]
    CANCELLED --> [*]
```

---

## 5. Security Posture & RBAC Implementation
1. **Authentication:** Cryptographically signed JWT tokens with 24-hour expiration, subject user ID, and embedded role claims.
2. **Role Boundaries:**
   - `EMPLOYEE`: Can only query their own balances, history, and submit applications. Blocked (403 Forbidden) from approval endpoints.
   - `MANAGER`: Can review direct report requests for Tier 1 sign-off.
   - `HR_ADMIN` & `VP_EXECUTIVE`: Can execute Tier 2 sign-offs, manage blackout windows, and perform emergency policy overrides.
3. **HTTP Security Headers:**
   - `X-Content-Type-Options: nosniff` (MIME confusion defense)
   - `X-Frame-Options: DENY` (Clickjacking protection)
   - `X-XSS-Protection: 1; mode=block` (Cross-site scripting protection)
   - `Strict-Transport-Security` (Enforced encrypted transport)
