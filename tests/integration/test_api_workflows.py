"""
LeaveFlow Pro - Integration Test Suite: End-to-End API Workflows
Validates multi-tier state machine transitions, balance deductions, and rollback mechanisms.
"""

from datetime import date, timedelta
import pytest


def test_leave_calculation_simulator_endpoint(client, employee_token):
    """Verifies that the /api/leaves/calculate endpoint returns accurate sandwich calculations."""
    fri = "2026-09-11"
    mon = "2026-09-14"
    res = client.post(
        "/api/leaves/calculate",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "employee_id": 4,
            "leave_type": "PAID_ANNUAL",
            "start_date": fri,
            "end_date": mon
        }
    )
    assert res.status_code == 200
    data = res.json()
    assert data["sandwich_rule_applied"] is True
    assert data["penalty_days"] == 2
    assert data["total_deduction"] == 4.0


def test_single_tier_approval_flow(client, employee_token, manager_token):
    """
    Test: 2-day leave application (<= 3 days threshold, non-blackout)
    1. Employee submits request. Status becomes PENDING_MANAGER.
    2. Manager approves. Status transitions directly to APPROVED.
    """
    # Tue-Wed of next week outside blackout
    start = "2026-08-18"
    end = "2026-08-19"

    # Step 1: Submit
    apply_res = client.post(
        "/api/leaves/apply",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "leave_type": "PAID_ANNUAL",
            "start_date": start,
            "end_date": end,
            "reason": "Mid-week doctor appointment and errands.",
            "has_medical_certificate": False,
            "is_emergency": False
        }
    )
    assert apply_res.status_code == 200
    leave_id = apply_res.json()["leave_id"]
    assert apply_res.json()["status"] == "PENDING_MANAGER"

    # Step 2: Manager Approves
    action_res = client.post(
        f"/api/leaves/{leave_id}/action",
        headers={"Authorization": f"Bearer {manager_token}"},
        json={
            "action": "APPROVE",
            "comment": "Approved, workload covered."
        }
    )
    assert action_res.status_code == 200
    assert action_res.json()["new_status"] == "APPROVED"


def test_multi_tier_approval_flow(client, employee_token, manager_token, hr_token):
    """
    Test: 4-day leave application (> 3 days threshold)
    1. Employee submits request. Status becomes PENDING_MANAGER (requires HR).
    2. Manager approves. Status transitions to PENDING_HR (Tier 1 complete).
    3. HR approves. Status transitions to APPROVED (Tier 2 complete).
    """
    # Mon-Thu (4 working days)
    start = "2026-08-24"
    end = "2026-08-27"

    # Step 1: Submit
    apply_res = client.post(
        "/api/leaves/apply",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "leave_type": "PAID_ANNUAL",
            "start_date": start,
            "end_date": end,
            "reason": "Family vacation abroad.",
            "has_medical_certificate": False,
            "is_emergency": False
        }
    )
    assert apply_res.status_code == 200
    leave_id = apply_res.json()["leave_id"]
    assert apply_res.json()["policy_summary"]["requires_hr_escalation"] is True

    # Step 2: Manager reviews -> Escalates to PENDING_HR
    mgr_res = client.post(
        f"/api/leaves/{leave_id}/action",
        headers={"Authorization": f"Bearer {manager_token}"},
        json={
            "action": "APPROVE",
            "comment": "Manager approved. Escalating for HR executive sign-off."
        }
    )
    assert mgr_res.status_code == 200
    assert mgr_res.json()["new_status"] == "PENDING_HR"

    # Step 3: HR Final Approval
    hr_res = client.post(
        f"/api/leaves/{leave_id}/action",
        headers={"Authorization": f"Bearer {hr_token}"},
        json={
            "action": "APPROVE",
            "comment": "HR final sign-off granted."
        }
    )
    assert hr_res.status_code == 200
    assert hr_res.json()["new_status"] == "APPROVED"


def test_leave_cancellation_and_balance_refund(client, employee_token):
    """Verifies that cancelling a leave restores the deducted balance immediately."""
    # Check initial balance
    me_res = client.get("/api/leaves/my", headers={"Authorization": f"Bearer {employee_token}"})
    initial_balance = me_res.json()["balances"]["paid_annual_balance"]

    start = (date.today() + timedelta(days=45)).isoformat()
    end = (date.today() + timedelta(days=46)).isoformat()

    # Submit leave (2 days)
    apply_res = client.post(
        "/api/leaves/apply",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "leave_type": "PAID_ANNUAL",
            "start_date": start,
            "end_date": end,
            "reason": "Tentative personal errands.",
            "has_medical_certificate": False,
            "is_emergency": False
        }
    )
    leave_id = apply_res.json()["leave_id"]

    # Cancel leave
    cancel_res = client.post(
        f"/api/leaves/{leave_id}/cancel",
        headers={"Authorization": f"Bearer {employee_token}"}
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["new_status"] == "CANCELLED"

    # Verify balance restored
    after_res = client.get("/api/leaves/my", headers={"Authorization": f"Bearer {employee_token}"})
    assert after_res.json()["balances"]["paid_annual_balance"] == initial_balance
