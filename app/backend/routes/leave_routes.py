"""
LeaveFlow Pro - Leave Lifecycle API Routes
Handles leave calculations, submissions, approvals, cancellations, and history.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from app.backend.database import get_db_connection
from app.backend.models import (
    LeaveActionRequest,
    LeaveApplicationCreate,
    LeaveCalculationRequest,
    LeaveRecord,
    LeaveStatus,
    PolicyEvaluationResult,
    Role,
    UserBase,
)
from app.backend.security import get_current_user, require_roles
from app.backend.services.policy_engine import PolicyEngine
from app.backend.services.workflow_service import WorkflowService

router = APIRouter(prefix="/leaves", tags=["Leaves"])


@router.post("/calculate", response_model=PolicyEvaluationResult)
def calculate_leave_impact(
    req: LeaveCalculationRequest,
    current_user: UserBase = Depends(get_current_user)
):
    """
    Live simulator endpoint: Computes working days, evaluates sandwich rule,
    checks team capacity, probation limits, and multi-tier escalation needs.
    """
    # Allow user to simulate for themselves or HR to simulate for others
    target_user = current_user
    if current_user.role in [Role.HR_ADMIN, Role.VP_EXECUTIVE, Role.MANAGER] and req.employee_id != current_user.id:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, email, full_name, role, department, manager_id, hire_date, is_active FROM users WHERE id = ?", (req.employee_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            from datetime import date
            target_user = UserBase(
                id=row["id"], email=row["email"], full_name=row["full_name"],
                role=Role(row["role"]), department=row["department"],
                manager_id=row["manager_id"], hire_date=date.fromisoformat(row["hire_date"]),
                is_active=bool(row["is_active"])
            )

    return PolicyEngine.evaluate_leave_request(
        user=target_user,
        leave_type=req.leave_type,
        start_date=req.start_date,
        end_date=req.end_date
    )


@router.post("/apply")
def apply_leave(
    application: LeaveApplicationCreate,
    current_user: UserBase = Depends(get_current_user)
):
    """Submits a leave request, applies policy engine validation, and starts multi-tier workflow."""
    return WorkflowService.apply_for_leave(user=current_user, application=application)


@router.get("/my")
def get_my_leaves(current_user: UserBase = Depends(get_current_user)):
    """Retrieves current user's leave balances, active requests, and complete history."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Get balances
    cursor.execute("SELECT * FROM leave_balances WHERE employee_id = ?", (current_user.id,))
    balance_row = cursor.fetchone()
    balances = dict(balance_row) if balance_row else {
        "paid_annual_balance": 0.0, "sick_leave_balance": 0.0, "comp_off_balance": 0.0, "unpaid_leave_count": 0.0
    }

    # Get requests
    cursor.execute("""
    SELECT lr.*, u.full_name as employee_name, u.department
    FROM leave_requests lr
    JOIN users u ON lr.employee_id = u.id
    WHERE lr.employee_id = ?
    ORDER BY lr.id DESC
    """, (current_user.id,))
    leave_rows = cursor.fetchall()
    conn.close()

    leaves = [dict(r) for r in leave_rows]
    return {
        "user": current_user.model_dump(),
        "balances": balances,
        "leaves": leaves
    }


@router.get("/pending")
def get_pending_approvals(
    current_user: UserBase = Depends(require_roles([Role.MANAGER, Role.HR_ADMIN, Role.VP_EXECUTIVE]))
):
    """
    Retrieves the approvals queue tailored to the reviewer:
    - Managers see their direct report's PENDING_MANAGER requests.
    - HR & VP see PENDING_HR and escalated requests company-wide.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    if current_user.role == Role.MANAGER:
        cursor.execute("""
        SELECT lr.*, u.full_name as employee_name, u.department, u.email as employee_email
        FROM leave_requests lr
        JOIN users u ON lr.employee_id = u.id
        WHERE u.manager_id = ? AND lr.status IN ('PENDING_MANAGER', 'AUTO_ESCALATED')
        ORDER BY lr.id ASC
        """, (current_user.id,))
    else:  # HR_ADMIN or VP_EXECUTIVE
        cursor.execute("""
        SELECT lr.*, u.full_name as employee_name, u.department, u.email as employee_email
        FROM leave_requests lr
        JOIN users u ON lr.employee_id = u.id
        WHERE lr.status IN ('PENDING_HR', 'PENDING_MANAGER', 'AUTO_ESCALATED')
        ORDER BY lr.id ASC
        """)

    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.post("/{leave_id}/action")
def process_leave_action(
    leave_id: int,
    action_req: LeaveActionRequest,
    current_user: UserBase = Depends(require_roles([Role.MANAGER, Role.HR_ADMIN, Role.VP_EXECUTIVE]))
):
    """Executes APPROVE, REJECT, or ESCALATE on a target leave request."""
    return WorkflowService.process_action(
        leave_id=leave_id,
        actor=current_user,
        action=action_req.action,
        comment=action_req.comment
    )


@router.post("/{leave_id}/cancel")
def cancel_leave(
    leave_id: int,
    current_user: UserBase = Depends(get_current_user)
):
    """Cancels a leave request and triggers automatic balance restoration."""
    return WorkflowService.cancel_leave(leave_id=leave_id, actor=current_user)
