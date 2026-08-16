"""
LeaveFlow Pro - Multi-Tier Workflow & State Machine Service
Orchestrates leave submissions, approval transitions, balance deductions, and cancellations.
"""

from datetime import datetime
from typing import List, Optional
from fastapi import HTTPException, status
from app.backend.database import get_db_connection
from app.backend.models import (
    LeaveApplicationCreate,
    LeaveRecord,
    LeaveStatus,
    LeaveType,
    Role,
    UserBase,
)
from app.backend.services.audit_service import AuditService
from app.backend.services.policy_engine import PolicyEngine


class WorkflowService:
    @staticmethod
    def apply_for_leave(user: UserBase, application: LeaveApplicationCreate) -> dict:
        """Evaluates policy, creates leave record, deducts balance, and transitions state."""
        # Run Policy Engine evaluation
        policy_result = PolicyEngine.evaluate_leave_request(
            user=user,
            leave_type=application.leave_type,
            start_date=application.start_date,
            end_date=application.end_date,
            has_medical_cert=application.has_medical_certificate,
            is_emergency=application.is_emergency
        )

        if not policy_result.is_eligible:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "message": "Policy validation failed.",
                    "violations": policy_result.violations,
                    "warnings": policy_result.warnings
                }
            )

        conn = get_db_connection()
        cursor = conn.cursor()
        now_str = datetime.utcnow().isoformat()

        # Deduct balance immediately
        deduction = policy_result.total_deduction
        if application.leave_type == LeaveType.PAID_ANNUAL:
            cursor.execute("UPDATE leave_balances SET paid_annual_balance = paid_annual_balance - ? WHERE employee_id = ?", (deduction, user.id))
        elif application.leave_type == LeaveType.SICK_LEAVE:
            cursor.execute("UPDATE leave_balances SET sick_leave_balance = sick_leave_balance - ? WHERE employee_id = ?", (deduction, user.id))
        elif application.leave_type == LeaveType.COMPENSATORY_OFF:
            cursor.execute("UPDATE leave_balances SET comp_off_balance = comp_off_balance - ? WHERE employee_id = ?", (deduction, user.id))
        elif application.leave_type == LeaveType.UNPAID_LEAVE:
            cursor.execute("UPDATE leave_balances SET unpaid_leave_count = unpaid_leave_count + ? WHERE employee_id = ?", (deduction, user.id))

        # Initial Status
        initial_status = LeaveStatus.PENDING_MANAGER.value
        requires_hr = 1 if policy_result.requires_hr_escalation else 0

        cursor.execute("""
        INSERT INTO leave_requests (
            employee_id, leave_type, start_date, end_date, working_days,
            sandwich_penalty_days, total_days_deducted, status, reason,
            has_medical_cert, is_emergency, requires_hr_approval,
            delegate_employee_id, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user.id,
            application.leave_type.value,
            application.start_date.isoformat(),
            application.end_date.isoformat(),
            policy_result.working_days,
            policy_result.penalty_days,
            policy_result.total_deduction,
            initial_status,
            application.reason,
            1 if application.has_medical_certificate else 0,
            1 if application.is_emergency else 0,
            requires_hr,
            application.delegate_employee_id,
            now_str,
            now_str
        ))

        leave_id = cursor.lastrowid
        conn.commit()
        conn.close()

        # Audit Log
        escalation_info = f" [Multi-Tier Required: {', '.join(policy_result.escalation_reasons)}]" if requires_hr else ""
        AuditService.log_action(
            leave_id=leave_id,
            actor=user,
            action_type="SUBMIT_REQUEST",
            details=f"Submitted {application.leave_type.value} for {policy_result.total_deduction} days ({policy_result.working_days} working + {policy_result.penalty_days} sandwich).{escalation_info}"
        )

        return {
            "leave_id": leave_id,
            "status": initial_status,
            "policy_summary": policy_result.model_dump()
        }

    @staticmethod
    def process_action(
        leave_id: int,
        actor: UserBase,
        action: str,  # APPROVE, REJECT, ESCALATE
        comment: Optional[str] = ""
    ) -> dict:
        """Processes approval, rejection, or escalation based on actor role and policy tier."""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM leave_requests WHERE id = ?", (leave_id,))
        leave = cursor.fetchone()

        if not leave:
            conn.close()
            raise HTTPException(status_code=404, detail="Leave request not found.")

        current_status = LeaveStatus(leave["status"])
        requires_hr = bool(leave["requires_hr_approval"])
        now_str = datetime.utcnow().isoformat()

        # Authorization Checks
        if actor.role == Role.EMPLOYEE:
            conn.close()
            raise HTTPException(status_code=403, detail="Employees cannot review leave requests.")

        if action == "REJECT":
            # Restore deducted balance
            deduction = leave["total_days_deducted"]
            l_type = leave["leave_type"]
            emp_id = leave["employee_id"]

            if l_type == LeaveType.PAID_ANNUAL.value:
                cursor.execute("UPDATE leave_balances SET paid_annual_balance = paid_annual_balance + ? WHERE employee_id = ?", (deduction, emp_id))
            elif l_type == LeaveType.SICK_LEAVE.value:
                cursor.execute("UPDATE leave_balances SET sick_leave_balance = sick_leave_balance + ? WHERE employee_id = ?", (deduction, emp_id))
            elif l_type == LeaveType.COMPENSATORY_OFF.value:
                cursor.execute("UPDATE leave_balances SET comp_off_balance = comp_off_balance + ? WHERE employee_id = ?", (deduction, emp_id))
            elif l_type == LeaveType.UNPAID_LEAVE.value:
                cursor.execute("UPDATE leave_balances SET unpaid_leave_count = unpaid_leave_count - ? WHERE employee_id = ?", (deduction, emp_id))

            new_status = LeaveStatus.REJECTED.value
            cursor.execute("""
            UPDATE leave_requests
            SET status = ?, manager_comment = COALESCE(manager_comment, ?), hr_comment = ?, updated_at = ?
            WHERE id = ?
            """, (new_status, comment, comment if actor.role in [Role.HR_ADMIN, Role.VP_EXECUTIVE] else None, now_str, leave_id))

            conn.commit()
            conn.close()

            AuditService.log_action(
                leave_id=leave_id,
                actor=actor,
                action_type="REJECT",
                details=f"Leave request rejected by {actor.role.value} ({actor.full_name}). Reason: {comment or 'No comment provided.'}"
            )
            return {"leave_id": leave_id, "new_status": new_status, "message": "Leave request rejected."}

        elif action == "APPROVE":
            if current_status == LeaveStatus.PENDING_MANAGER:
                if actor.role == Role.MANAGER:
                    if requires_hr:
                        # Moves to secondary tier (PENDING_HR)
                        new_status = LeaveStatus.PENDING_HR.value
                        cursor.execute("""
                        UPDATE leave_requests
                        SET status = ?, manager_comment = ?, updated_at = ?
                        WHERE id = ?
                        """, (new_status, comment, now_str, leave_id))

                        conn.commit()
                        conn.close()
                        AuditService.log_action(
                            leave_id=leave_id,
                            actor=actor,
                            action_type="MANAGER_APPROVE_ESCALATE",
                            details=f"Manager approved. Escalated to HR/VP for secondary tier sign-off. Comment: {comment}"
                        )
                        return {"leave_id": leave_id, "new_status": new_status, "message": "Manager approved. Escalated to HR queue."}
                    else:
                        # Single-tier: fully approved
                        new_status = LeaveStatus.APPROVED.value
                        cursor.execute("""
                        UPDATE leave_requests
                        SET status = ?, manager_comment = ?, updated_at = ?
                        WHERE id = ?
                        """, (new_status, comment, now_str, leave_id))

                        conn.commit()
                        conn.close()
                        AuditService.log_action(
                            leave_id=leave_id,
                            actor=actor,
                            action_type="FINAL_APPROVAL",
                            details=f"Fully approved by Manager ({actor.full_name}). Comment: {comment}"
                        )
                        return {"leave_id": leave_id, "new_status": new_status, "message": "Leave request fully approved."}

                elif actor.role in [Role.HR_ADMIN, Role.VP_EXECUTIVE]:
                    # HR/VP can fast-track final approve directly
                    new_status = LeaveStatus.APPROVED.value
                    cursor.execute("""
                    UPDATE leave_requests
                    SET status = ?, hr_comment = ?, updated_at = ?
                    WHERE id = ?
                    """, (new_status, comment, now_str, leave_id))

                    conn.commit()
                    conn.close()
                    AuditService.log_action(
                        leave_id=leave_id,
                        actor=actor,
                        action_type="ADMIN_DIRECT_APPROVAL",
                        details=f"Directly approved by {actor.role.value} ({actor.full_name}). Comment: {comment}"
                    )
                    return {"leave_id": leave_id, "new_status": new_status, "message": "Leave approved by executive override."}

            elif current_status == LeaveStatus.PENDING_HR:
                if actor.role not in [Role.HR_ADMIN, Role.VP_EXECUTIVE]:
                    conn.close()
                    raise HTTPException(status_code=403, detail="Secondary tier sign-off requires HR_ADMIN or VP_EXECUTIVE.")

                new_status = LeaveStatus.APPROVED.value
                cursor.execute("""
                UPDATE leave_requests
                SET status = ?, hr_comment = ?, updated_at = ?
                WHERE id = ?
                """, (new_status, comment, now_str, leave_id))

                conn.commit()
                conn.close()
                AuditService.log_action(
                    leave_id=leave_id,
                    actor=actor,
                    action_type="HR_FINAL_APPROVAL",
                    details=f"Secondary tier approved by {actor.role.value} ({actor.full_name}). Comment: {comment}"
                )
                return {"leave_id": leave_id, "new_status": new_status, "message": "Leave request fully approved by HR/VP."}

            else:
                conn.close()
                raise HTTPException(status_code=400, detail=f"Cannot approve leave in status '{current_status.value}'.")

        elif action == "ESCALATE":
            new_status = LeaveStatus.AUTO_ESCALATED.value
            cursor.execute("""
            UPDATE leave_requests
            SET status = ?, hr_comment = ?, updated_at = ?
            WHERE id = ?
            """, (new_status, f"Escalated by {actor.full_name}: {comment}", now_str, leave_id))

            conn.commit()
            conn.close()
            AuditService.log_action(
                leave_id=leave_id,
                actor=actor,
                action_type="ESCALATION",
                details=f"Request escalated to executive review. Reason: {comment}"
            )
            return {"leave_id": leave_id, "new_status": new_status, "message": "Leave request escalated."}

        conn.close()
        raise HTTPException(status_code=400, detail="Invalid action.")

    @staticmethod
    def cancel_leave(leave_id: int, actor: UserBase) -> dict:
        """Cancels a leave request and rolls back deducted balance."""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM leave_requests WHERE id = ?", (leave_id,))
        leave = cursor.fetchone()

        if not leave:
            conn.close()
            raise HTTPException(status_code=404, detail="Leave request not found.")

        # Only requester or HR/Manager can cancel
        if actor.id != leave["employee_id"] and actor.role not in [Role.HR_ADMIN, Role.VP_EXECUTIVE, Role.MANAGER]:
            conn.close()
            raise HTTPException(status_code=403, detail="You do not have permission to cancel this leave.")

        if leave["status"] in [LeaveStatus.CANCELLED.value, LeaveStatus.REJECTED.value]:
            conn.close()
            raise HTTPException(status_code=400, detail=f"Leave is already {leave['status']}.")

        # Restore balance
        deduction = leave["total_days_deducted"]
        l_type = leave["leave_type"]
        emp_id = leave["employee_id"]

        if l_type == LeaveType.PAID_ANNUAL.value:
            cursor.execute("UPDATE leave_balances SET paid_annual_balance = paid_annual_balance + ? WHERE employee_id = ?", (deduction, emp_id))
        elif l_type == LeaveType.SICK_LEAVE.value:
            cursor.execute("UPDATE leave_balances SET sick_leave_balance = sick_leave_balance + ? WHERE employee_id = ?", (deduction, emp_id))
        elif l_type == LeaveType.COMPENSATORY_OFF.value:
            cursor.execute("UPDATE leave_balances SET comp_off_balance = comp_off_balance + ? WHERE employee_id = ?", (deduction, emp_id))
        elif l_type == LeaveType.UNPAID_LEAVE.value:
            cursor.execute("UPDATE leave_balances SET unpaid_leave_count = unpaid_leave_count - ? WHERE employee_id = ?", (deduction, emp_id))

        now_str = datetime.utcnow().isoformat()
        cursor.execute("UPDATE leave_requests SET status = 'CANCELLED', updated_at = ? WHERE id = ?", (now_str, leave_id))
        conn.commit()
        conn.close()

        AuditService.log_action(
            leave_id=leave_id,
            actor=actor,
            action_type="CANCEL_REQUEST",
            details=f"Leave cancelled by {actor.role.value} ({actor.full_name}). Balance of {deduction} days restored."
        )

        return {"leave_id": leave_id, "new_status": "CANCELLED", "message": "Leave cancelled and balance restored."}
