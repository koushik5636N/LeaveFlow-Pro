"""
LeaveFlow Pro - E2E Multi-User Workflow Simulation Test Suite
Simulates the complete real-world user journey across multiple browser sessions/actors:
1. Sarah applies for a 4-day vacation bridging a weekend (Sandwich Rule active).
2. David (Manager) logs in, reviews the policy flags, and approves Tier 1.
3. Elena (HR Director) reviews the escalated request and grants final approval.
4. Sarah verifies her updated balance and immutable audit trail.
"""

from datetime import date, timedelta
import pytest


def test_complete_e2e_journey(client, employee_token, manager_token, hr_token):
    # Step 1: Sarah logs in and checks balance
    profile = client.get("/api/leaves/my", headers={"Authorization": f"Bearer {employee_token}"}).json()
    initial_paid = profile["balances"]["paid_annual_balance"]
    assert initial_paid > 0

    # Step 2: Sarah simulates dates (Friday to next Wednesday, 4 working days)
    fri = "2026-10-09"
    wed = "2026-10-14"
    sim = client.post(
        "/api/leaves/calculate",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "employee_id": 4,
            "leave_type": "PAID_ANNUAL",
            "start_date": fri,
            "end_date": wed
        }
    ).json()

    assert sim["is_eligible"] is True
    assert sim["sandwich_rule_applied"] is True
    assert sim["penalty_days"] == 2  # Sat + Sun
    assert sim["working_days"] == 4  # Fri, Mon, Tue, Wed
    assert sim["total_deduction"] == 6.0  # 4 + 2
    assert sim["requires_hr_escalation"] is True

    # Step 3: Sarah submits leave
    apply_res = client.post(
        "/api/leaves/apply",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "leave_type": "PAID_ANNUAL",
            "start_date": fri,
            "end_date": wed,
            "reason": "Autumn retreat with family.",
            "has_medical_certificate": False,
            "is_emergency": False
        }
    )
    assert apply_res.status_code == 200
    leave_id = apply_res.json()["leave_id"]

    # Step 4: Manager David logs in, finds request in pending queue
    pending_res = client.get("/api/leaves/pending", headers={"Authorization": f"Bearer {manager_token}"}).json()
    sarah_req = next((r for r in pending_res if r["id"] == leave_id), None)
    assert sarah_req is not None
    assert sarah_req["total_days_deducted"] == 6.0

    # Step 5: Manager approves Tier 1
    mgr_action = client.post(
        f"/api/leaves/{leave_id}/action",
        headers={"Authorization": f"Bearer {manager_token}"},
        json={"action": "APPROVE", "comment": "Engineering sprint capacity planned. Forwarding to HR."}
    ).json()
    assert mgr_action["new_status"] == "PENDING_HR"

    # Step 6: HR Director Elena logs in and grants Tier 2 final approval
    hr_pending = client.get("/api/leaves/pending", headers={"Authorization": f"Bearer {hr_token}"}).json()
    escalated_req = next((r for r in hr_pending if r["id"] == leave_id), None)
    assert escalated_req is not None

    hr_action = client.post(
        f"/api/leaves/{leave_id}/action",
        headers={"Authorization": f"Bearer {hr_token}"},
        json={"action": "APPROVE", "comment": "Executive leave policy verified. Approved."}
    ).json()
    assert hr_action["new_status"] == "APPROVED"

    # Step 7: Sarah checks final balance and audit logs
    updated_profile = client.get("/api/leaves/my", headers={"Authorization": f"Bearer {employee_token}"}).json()
    assert updated_profile["balances"]["paid_annual_balance"] == initial_paid - 6.0

    audit_logs = client.get(f"/api/audit/logs?leave_id={leave_id}", headers={"Authorization": f"Bearer {employee_token}"}).json()
    action_types = [a["action_type"] for a in audit_logs]
    assert "SUBMIT_REQUEST" in action_types
    assert "MANAGER_APPROVE_ESCALATE" in action_types
    assert "HR_FINAL_APPROVAL" in action_types
