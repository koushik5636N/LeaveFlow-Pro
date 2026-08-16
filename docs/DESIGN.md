# LeaveFlow Pro — Technical Design Document
**System:** Enterprise Leave Management, Policy Enforcement & Multi-Tier Workflow Engine  
**Version:** 1.0.0  

---

## 1. Relational Data Model

### Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--|| LEAVE_BALANCES : owns
    USERS ||--o{ LEAVE_REQUESTS : submits
    USERS ||--o{ AUDIT_LOGS : performs
    LEAVE_REQUESTS ||--o{ AUDIT_LOGS : tracks
    
    USERS {
        int id PK
        string email UK
        string password_hash
        string full_name
        string role
        string department
        int manager_id FK
        string hire_date
        int is_active
    }
    
    LEAVE_BALANCES {
        int employee_id PK, FK
        float paid_annual_balance
        float sick_leave_balance
        float comp_off_balance
        float unpaid_leave_count
    }
    
    LEAVE_REQUESTS {
        int id PK
        int employee_id FK
        string leave_type
        string start_date
        string end_date
        int working_days
        int sandwich_penalty_days
        float total_days_deducted
        string status
        string reason
        int has_medical_cert
        int is_emergency
        int requires_hr_approval
        string manager_comment
        string hr_comment
        int delegate_employee_id FK
        string created_at
        string updated_at
    }
    
    BLACKOUT_PERIODS {
        int id PK
        string title
        string department
        string start_date
        string end_date
        string reason
    }
    
    AUDIT_LOGS {
        int id PK
        int leave_id FK
        int actor_id FK
        string actor_name
        string actor_role
        string action_type
        string details
        string timestamp
    }
```

---

## 2. Policy Engine Evaluation Matrix

| Policy Rule | Condition | Outcome / Enforcement |
| :--- | :--- | :--- |
| **Sandwich Rule (Internal)** | Request spans a weekend (e.g. Fri to Mon) with working days on both sides | Adds intervening weekend days (2 days) to total deduction. |
| **Sandwich Rule (Adjacent)** | Request starts Monday and employee had prior Friday approved, or vice versa | Detects cross-weekend adjacency and adds 2 penalty days. |
| **Sick Leave Exemption** | Leave type is `SICK_LEAVE` | Exempt from sandwich rule penalty. |
| **Probation Limit** | Tenure &lt; 90 days from `hire_date` | Caps allowable `PAID_ANNUAL` leave to accrued quota (1 day/month served). |
| **Medical Documentation** | Consecutive sick leave &gt; 2 working days | Requires `has_medical_certificate = True` unless flagged as Emergency. |
| **Emergency Sick Grace** | `is_emergency = True` and `leave_type = SICK_LEAVE` | Grants 72-hour retrospective upload window with compliance reminder. |
| **Advance Notice Rule** | Planned leave &gt; 3 working days | Requires $\ge 5$ business days advance notice from current date. |
| **Department Capacity** | Projected team presence &lt; 70% on requested dates | Flags capacity warning and triggers multi-tier HR review. |
| **Blackout Period Conflict**| Request dates overlap with active Blackout window | Requires executive HR/VP sign-off and flags conflict reason. |

---

## 3. REST API Specifications

### Authentication & Identities
- `POST /api/auth/login`: Authenticates user credentials and returns JWT Bearer token.
- `POST /api/auth/switch-demo-user`: Generates token for evaluator demo persona (Sarah, David, Elena, Marcus, Alex).
- `GET /api/auth/users`: Lists available demo users and hierarchy.
- `GET /api/auth/me`: Returns current user's authenticated profile.

### Leaves & Calculations
- `POST /api/leaves/calculate`: Live simulator endpoint. Evaluates sandwich rule, working days, probation limits, and multi-tier escalation triggers without saving to database.
- `POST /api/leaves/apply`: Submits formal leave request, executes atomic balance reservation, and enters workflow queue.
- `GET /api/leaves/my`: Returns current user's balances and historical/active requests.
- `GET /api/leaves/pending`: Reviewer inbox filtered by persona role (`MANAGER` sees direct reports, `HR_ADMIN`/`VP_EXECUTIVE` sees multi-tier queue).
- `POST /api/leaves/{id}/action`: Processes `APPROVE`, `REJECT`, or `ESCALATE` with required comment.
- `POST /api/leaves/{id}/cancel`: Cancels leave and restores deducted balances.

### Policies & Auditing
- `GET /api/policies/config`: Returns active policy parameters (Sandwich rule toggle, capacity threshold, probation duration).
- `GET /api/policies/blackout-periods`: Returns corporate blackout dates.
- `GET /api/policies/department-schedule`: Returns department absence schedule.
- `GET /api/audit/logs`: Fetches immutable audit logs with optional `leave_id` filtering.

---

## 4. Error Handling & HTTP Status Code Taxonomy

| HTTP Status Code | Meaning | Example Trigger |
| :--- | :--- | :--- |
| `200 OK` | Successful retrieval or workflow state transition | Successful calculation, approval, or balance lookup. |
| `401 Unauthorized` | Missing, expired, or tampered JWT token | Requesting `/api/leaves/my` without Bearer header. |
| `403 Forbidden` | Authenticated user lacks required RBAC role | Employee attempting to review manager queue or approve requests. |
| `404 Not Found` | Target entity does not exist | Submitting action against non-existent leave ID. |
| `422 Unprocessable` | Domain policy violation or invalid input schema | Requesting more days than available balance; end_date before start_date. |
| `500 Server Error` | Unhandled system exception | Caught gracefully with sanitized error response. |
