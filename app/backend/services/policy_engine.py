"""
LeaveFlow Pro - Enterprise Policy Enforcement Engine
Implements the Sandwich Rule, Department Capacity Checks, Probation Limits,
Advance Notice Rules, and Multi-Tier Escalation Triggers.
"""

from datetime import date, timedelta
from typing import List, Tuple
from app.backend.config import settings
from app.backend.database import get_db_connection
from app.backend.models import (
    Department,
    LeaveCalculationRequest,
    LeaveType,
    PolicyEvaluationResult,
    Role,
    SandwichDetail,
    UserBase,
)


class PolicyEngine:
    @staticmethod
    def is_weekend(d: date) -> bool:
        """Returns True if date is Saturday (5) or Sunday (6)."""
        return d.weekday() >= 5

    @classmethod
    def calculate_working_days(cls, start_date: date, end_date: date) -> int:
        """Counts standard Monday-Friday working days in the range."""
        current = start_date
        working_days = 0
        while current <= end_date:
            if not cls.is_weekend(current):
                working_days += 1
            current += timedelta(days=1)
        return working_days

    @classmethod
    def evaluate_sandwich_rule(
        cls,
        employee_id: int,
        leave_type: LeaveType,
        start_date: date,
        end_date: date
    ) -> SandwichDetail:
        """
        Sandwich Rule Logic:
        If a leave request spans across a weekend (e.g., Friday to Monday) OR bridges
        an existing approved leave immediately preceding or following a weekend,
        intervening weekend days are counted as deducted leave days.
        """
        if not settings.SANDWICH_RULE_ENABLED or leave_type == LeaveType.SICK_LEAVE:
            working_days = cls.calculate_working_days(start_date, end_date)
            return SandwichDetail(
                is_sandwich_applied=False,
                working_days=working_days,
                weekend_days_penalized=0,
                total_deduction_days=float(working_days),
                reason="Sandwich rule exempt for this leave type or disabled."
            )

        working_days = cls.calculate_working_days(start_date, end_date)
        total_span_days = (end_date - start_date).days + 1
        weekend_days_in_span = total_span_days - working_days

        # Case 1: Internal weekend spanning (e.g. Fri to Mon)
        # If spans across at least one weekend AND has working days on both sides of that weekend
        if weekend_days_in_span > 0 and working_days >= 2:
            # Check if it starts on or before Friday and ends on or after Monday
            starts_before_weekend = start_date.weekday() < 5
            ends_after_weekend = end_date.weekday() < 5 and end_date.weekday() >= 0
            if starts_before_weekend and ends_after_weekend and (end_date - start_date).days >= 3:
                return SandwichDetail(
                    is_sandwich_applied=True,
                    working_days=working_days,
                    weekend_days_penalized=weekend_days_in_span,
                    total_deduction_days=float(working_days + weekend_days_in_span),
                    reason=f"Sandwich Rule Applied: Range bridges {weekend_days_in_span} weekend day(s). Total deduction: {working_days + weekend_days_in_span} days."
                )

        # Case 2: Adjacent existing leave across weekend (e.g. Employee already has Friday approved, now applies Monday)
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check if applying on Monday (weekday 0) and Friday before (delta -3) was an approved leave
        additional_penalty = 0
        sandwich_reason = ""

        if start_date.weekday() == 0:  # Monday
            prev_friday = start_date - timedelta(days=3)
            cursor.execute("""
            SELECT id FROM leave_requests
            WHERE employee_id = ? AND status = 'APPROVED'
              AND ? BETWEEN start_date AND end_date
            """, (employee_id, prev_friday.isoformat()))
            if cursor.fetchone():
                additional_penalty = 2
                sandwich_reason = "Sandwich Rule Applied: Consecutive to approved Friday leave across weekend."

        elif end_date.weekday() == 4:  # Friday
            next_monday = end_date + timedelta(days=3)
            cursor.execute("""
            SELECT id FROM leave_requests
            WHERE employee_id = ? AND status = 'APPROVED'
              AND ? BETWEEN start_date AND end_date
            """, (employee_id, next_monday.isoformat()))
            if cursor.fetchone():
                additional_penalty = 2
                sandwich_reason = "Sandwich Rule Applied: Consecutive to approved Monday leave across weekend."

        conn.close()

        if additional_penalty > 0:
            return SandwichDetail(
                is_sandwich_applied=True,
                working_days=working_days,
                weekend_days_penalized=additional_penalty,
                total_deduction_days=float(working_days + additional_penalty),
                reason=sandwich_reason
            )

        return SandwichDetail(
            is_sandwich_applied=False,
            working_days=working_days,
            weekend_days_penalized=0,
            total_deduction_days=float(working_days),
            reason="No sandwich weekend bridge detected."
        )

    @classmethod
    def check_department_capacity(
        cls,
        department: Department,
        start_date: date,
        end_date: date,
        requesting_employee_id: int
    ) -> Tuple[bool, float, str]:
        """
        Calculates team presence percentage on each requested working day.
        Returns (is_capacity_safe, lowest_capacity_pct, details).
        """
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) as total FROM users WHERE department = ? AND is_active = 1", (department.value,))
        total_dept_members = cursor.fetchone()["total"]

        if total_dept_members <= 1:
            conn.close()
            return True, 100.0, "Department has 1 member."

        current = start_date
        lowest_capacity = 100.0
        worst_day = None

        while current <= end_date:
            if not cls.is_weekend(current):
                # Count approved leaves on this day (excluding current requester)
                cursor.execute("""
                SELECT COUNT(DISTINCT lr.employee_id) as count
                FROM leave_requests lr
                JOIN users u ON lr.employee_id = u.id
                WHERE u.department = ?
                  AND lr.status = 'APPROVED'
                  AND lr.employee_id != ?
                  AND ? BETWEEN lr.start_date AND lr.end_date
                """, (department.value, requesting_employee_id, current.isoformat()))

                existing_absent = cursor.fetchone()["count"]
                # With requester also absent
                total_absent = existing_absent + 1
                present_count = max(0, total_dept_members - total_absent)
                capacity_pct = (present_count / total_dept_members) * 100.0

                if capacity_pct < lowest_capacity:
                    lowest_capacity = capacity_pct
                    worst_day = current

            current += timedelta(days=1)

        conn.close()

        is_safe = lowest_capacity >= settings.MIN_DEPARTMENT_CAPACITY_PERCENT
        detail_msg = f"Minimum team presence on {worst_day}: {lowest_capacity:.1f}% (Threshold: {settings.MIN_DEPARTMENT_CAPACITY_PERCENT}%)."
        return is_safe, lowest_capacity, detail_msg

    @classmethod
    def check_blackout_conflict(cls, department: Department, start_date: date, end_date: date) -> Tuple[bool, List[str]]:
        """Checks if requested dates overlap with company or department blackout periods."""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT title, reason, start_date, end_date FROM blackout_periods
        WHERE department = ?
          AND NOT (end_date < ? OR start_date > ?)
        """, (department.value, start_date.isoformat(), end_date.isoformat()))

        conflicts = cursor.fetchall()
        conn.close()

        if conflicts:
            reasons = [f"Blackout Conflict: '{row['title']}' ({row['start_date']} to {row['end_date']}) - {row['reason']}" for row in conflicts]
            return True, reasons
        return False, []

    @classmethod
    def evaluate_leave_request(
        cls,
        user: UserBase,
        leave_type: LeaveType,
        start_date: date,
        end_date: date,
        has_medical_cert: bool = False,
        is_emergency: bool = False
    ) -> PolicyEvaluationResult:
        """Comprehensive policy evaluation matrix."""
        violations = []
        warnings = []
        escalation_reasons = []
        today = date.today()

        # 1. Base Working Days & Sandwich Rule
        sandwich = cls.evaluate_sandwich_rule(user.id, leave_type, start_date, end_date)
        working_days = sandwich.working_days
        total_deduction = sandwich.total_deduction_days

        if working_days <= 0:
            violations.append("Selected date range contains 0 working days.")

        # 2. Check Balances
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM leave_balances WHERE employee_id = ?", (user.id,))
        balance_row = cursor.fetchone()
        conn.close()

        if balance_row:
            if leave_type == LeaveType.PAID_ANNUAL and balance_row["paid_annual_balance"] < total_deduction:
                violations.append(f"Insufficient Annual Paid Leave balance. Required: {total_deduction} days, Available: {balance_row['paid_annual_balance']} days.")
            elif leave_type == LeaveType.SICK_LEAVE and balance_row["sick_leave_balance"] < total_deduction:
                violations.append(f"Insufficient Sick Leave balance. Required: {total_deduction} days, Available: {balance_row['sick_leave_balance']} days.")
            elif leave_type == LeaveType.COMPENSATORY_OFF and balance_row["comp_off_balance"] < total_deduction:
                violations.append(f"Insufficient Comp-Off balance. Required: {total_deduction} days, Available: {balance_row['comp_off_balance']} days.")

        # 3. Probation Period Policy Check
        days_since_hire = (today - user.hire_date).days
        if days_since_hire < settings.PROBATION_PERIOD_DAYS:
            max_allowed_accrual = (days_since_hire // 30 + 1) * settings.PROBATION_MAX_MONTHLY_ACCRUAL
            if leave_type == LeaveType.PAID_ANNUAL and total_deduction > max_allowed_accrual:
                violations.append(
                    f"Probation Policy: Employee is in 90-day probation ({days_since_hire} days served). "
                    f"Maximum allowable leave during this tenure is {max_allowed_accrual} day(s)."
                )

        # 4. Advance Notice Validation (>3 days requires 5 business days notice unless emergency)
        if working_days > settings.LONG_LEAVE_THRESHOLD_DAYS and not is_emergency:
            business_days_notice = cls.calculate_working_days(today, start_date)
            if business_days_notice < settings.ADVANCE_NOTICE_MIN_DAYS_FOR_LONG_LEAVE:
                warnings.append(
                    f"Notice Period Warning: Planned leave > 3 days requires {settings.ADVANCE_NOTICE_MIN_DAYS_FOR_LONG_LEAVE} business days advance notice (Found: {business_days_notice} days)."
                )
                escalation_reasons.append("Short advance notice for extended leave")

        # 5. Sick Leave Documentation Rule (>2 days requires medical cert, unless Emergency fast-track)
        if leave_type == LeaveType.SICK_LEAVE and working_days > settings.SICK_LEAVE_DOC_THRESHOLD_DAYS:
            if not has_medical_cert:
                if is_emergency:
                    warnings.append(
                        "Emergency Sick Leave Grace Window: Application accepted under emergency provision. "
                        "Medical documentation must be uploaded within 72 hours of resumption."
                    )
                else:
                    violations.append(
                        f"Sick Leave Policy: Medical certificate is mandatory for consecutive sick leave exceeding {settings.SICK_LEAVE_DOC_THRESHOLD_DAYS} days."
                    )

        # 6. Department Capacity Check
        capacity_safe, lowest_cap, cap_detail = cls.check_department_capacity(
            user.department, start_date, end_date, user.id
        )
        if not capacity_safe and not is_emergency:
            warnings.append(f"Department Capacity Alert: {cap_detail}")
            escalation_reasons.append(f"Department capacity drops below {settings.MIN_DEPARTMENT_CAPACITY_PERCENT}%")

        # 7. Blackout Periods
        in_blackout, blackout_reasons = cls.check_blackout_conflict(user.department, start_date, end_date)
        if in_blackout:
            for b_reason in blackout_reasons:
                warnings.append(b_reason)
            escalation_reasons.append("Leave request falls during mandatory Blackout Period")

        # 8. Multi-Tier Escalation Assessment
        requires_hr_escalation = (
            working_days > settings.LONG_LEAVE_THRESHOLD_DAYS or
            in_blackout or
            not capacity_safe or
            leave_type == LeaveType.UNPAID_LEAVE
        )

        if working_days > settings.LONG_LEAVE_THRESHOLD_DAYS:
            escalation_reasons.append(f"Leave duration ({working_days} days) exceeds {settings.LONG_LEAVE_THRESHOLD_DAYS} days standard manager threshold")

        return PolicyEvaluationResult(
            is_eligible=(len(violations) == 0),
            working_days=working_days,
            penalty_days=sandwich.weekend_days_penalized,
            total_deduction=total_deduction,
            sandwich_rule_applied=sandwich.is_sandwich_applied,
            requires_hr_escalation=requires_hr_escalation,
            escalation_reasons=escalation_reasons,
            warnings=warnings,
            violations=violations
        )
