"""
LeaveFlow Pro - Security & RBAC Integration Test Suite
Validates authentication enforcement, role boundaries, input sanitization, and audit trails.
"""

import pytest


def test_unauthenticated_request_rejected(client):
    """Endpoints requiring authentication must return 401."""
    res = client.get("/api/leaves/my")
    assert res.status_code == 401


def test_invalid_jwt_signature_rejected(client):
    """Forged JWT token must be rejected."""
    tampered_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIn0.invalid_signature"
    res = client.get("/api/leaves/my", headers={"Authorization": f"Bearer {tampered_token}"})
    assert res.status_code == 401


def test_employee_cannot_access_manager_approvals_queue(client, employee_token):
    """Regular employees must be blocked (403 Forbidden) from accessing reviewer queues."""
    res = client.get("/api/leaves/pending", headers={"Authorization": f"Bearer {employee_token}"})
    assert res.status_code == 403
    assert "Access denied" in res.json()["detail"]


def test_employee_cannot_approve_requests(client, employee_token):
    """Employees cannot execute approval actions."""
    res = client.post(
        "/api/leaves/1/action",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={"action": "APPROVE", "comment": "Self-approving"}
    )
    assert res.status_code == 403


def test_invalid_date_range_validation_error(client, employee_token):
    """Submitting end_date before start_date must fail with 422 Unprocessable Entity."""
    res = client.post(
        "/api/leaves/apply",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "leave_type": "PAID_ANNUAL",
            "start_date": "2026-10-10",
            "end_date": "2026-10-05",  # Invalid
            "reason": "Invalid chronological order test.",
            "has_medical_certificate": False,
            "is_emergency": False
        }
    )
    assert res.status_code == 422


def test_security_headers_present(client):
    """Ensures production security headers (X-Frame-Options, XSS, nosniff, HSTS) are returned."""
    res = client.get("/health")
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("X-XSS-Protection") == "1; mode=block"
    assert "Strict-Transport-Security" in res.headers
