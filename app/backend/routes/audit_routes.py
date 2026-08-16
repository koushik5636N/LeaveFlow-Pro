"""
LeaveFlow Pro - Audit Trail API Routes
Provides transparent, filterable audit event logs for compliance and accountability.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from app.backend.models import Role, UserBase
from app.backend.security import get_current_user, require_roles
from app.backend.services.audit_service import AuditService

router = APIRouter(prefix="/audit", tags=["Audit"])


@router.get("/logs")
def get_audit_logs(
    leave_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    current_user: UserBase = Depends(get_current_user)
):
    """Fetches immutable audit logs."""
    return AuditService.get_logs(leave_id=leave_id, limit=limit)
