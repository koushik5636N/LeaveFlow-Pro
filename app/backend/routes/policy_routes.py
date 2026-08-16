"""
LeaveFlow Pro - Policy & Department Capacity Routes
Provides visibility into corporate policy rules, blackout calendars, and team capacity heatmap.
"""

from datetime import date, timedelta
from fastapi import APIRouter, Depends
from app.backend.config import settings
from app.backend.database import get_db_connection
from app.backend.models import Department, UserBase
from app.backend.security import get_current_user

router = APIRouter(prefix="/policies", tags=["Policies"])


@router.get("/config")
def get_policy_configuration():
    """Returns active enterprise policy configuration parameters."""
    return {
        "sandwich_rule_enabled": settings.SANDWICH_RULE_ENABLED,
        "min_department_capacity_percent": settings.MIN_DEPARTMENT_CAPACITY_PERCENT,
        "probation_period_days": settings.PROBATION_PERIOD_DAYS,
        "probation_max_monthly_accrual": settings.PROBATION_MAX_MONTHLY_ACCRUAL,
        "advance_notice_min_days_for_long_leave": settings.ADVANCE_NOTICE_MIN_DAYS_FOR_LONG_LEAVE,
        "long_leave_threshold_days": settings.LONG_LEAVE_THRESHOLD_DAYS,
        "sick_leave_doc_threshold_days": settings.SICK_LEAVE_DOC_THRESHOLD_DAYS
    }


@router.get("/blackout-periods")
def get_blackout_periods():
    """Lists company-wide and department-specific blackout windows."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM blackout_periods ORDER BY start_date ASC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.get("/department-schedule")
def get_department_schedule(current_user: UserBase = Depends(get_current_user)):
    """Returns approved leaves across all employees for team calendar view."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT lr.id, lr.employee_id, u.full_name as employee_name, u.department,
           lr.leave_type, lr.start_date, lr.end_date, lr.working_days, lr.status
    FROM leave_requests lr
    JOIN users u ON lr.employee_id = u.id
    WHERE lr.status = 'APPROVED'
    ORDER BY lr.start_date ASC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]
