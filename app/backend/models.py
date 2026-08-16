"""
LeaveFlow Pro - Domain Models & Data Schemas
Defines core enums, Pydantic validation schemas, and database payload definitions.
"""

from datetime import date, datetime
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class Role(str, Enum):
    EMPLOYEE = "EMPLOYEE"
    MANAGER = "MANAGER"
    HR_ADMIN = "HR_ADMIN"
    VP_EXECUTIVE = "VP_EXECUTIVE"


class Department(str, Enum):
    ENGINEERING = "ENGINEERING"
    PRODUCT = "PRODUCT"
    SALES = "SALES"
    CUSTOMER_SUCCESS = "CUSTOMER_SUCCESS"
    PEOPLE_OPS = "PEOPLE_OPS"


class LeaveType(str, Enum):
    PAID_ANNUAL = "PAID_ANNUAL"
    SICK_LEAVE = "SICK_LEAVE"
    COMPENSATORY_OFF = "COMPENSATORY_OFF"
    UNPAID_LEAVE = "UNPAID_LEAVE"
    EMERGENCY_LEAVE = "EMERGENCY_LEAVE"


class LeaveStatus(str, Enum):
    DRAFT = "DRAFT"
    PENDING_MANAGER = "PENDING_MANAGER"
    PENDING_HR = "PENDING_HR"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
    AUTO_ESCALATED = "AUTO_ESCALATED"


class UserBase(BaseModel):
    id: int
    email: str
    full_name: str
    role: Role
    department: Department
    manager_id: Optional[int] = None
    hire_date: date
    is_active: bool = True


class UserAuth(BaseModel):
    email: str
    password: str


class LeaveBalance(BaseModel):
    employee_id: int
    paid_annual_balance: float
    sick_leave_balance: float
    comp_off_balance: float
    unpaid_leave_count: float


class LeaveCalculationRequest(BaseModel):
    employee_id: int
    leave_type: LeaveType
    start_date: date
    end_date: date

    @field_validator("end_date")
    @classmethod
    def validate_date_range(cls, end_date: date, info):
        start_date = info.data.get("start_date")
        if start_date and end_date < start_date:
            raise ValueError("end_date cannot be earlier than start_date")
        return end_date


class SandwichDetail(BaseModel):
    is_sandwich_applied: bool
    working_days: int
    weekend_days_penalized: int
    total_deduction_days: float
    reason: str


class PolicyEvaluationResult(BaseModel):
    is_eligible: bool
    working_days: int
    penalty_days: int
    total_deduction: float
    sandwich_rule_applied: bool
    requires_hr_escalation: bool
    escalation_reasons: List[str] = []
    warnings: List[str] = []
    violations: List[str] = []


class LeaveApplicationCreate(BaseModel):
    leave_type: LeaveType
    start_date: date
    end_date: date
    reason: str = Field(..., min_length=5, max_length=500)
    has_medical_certificate: bool = False
    is_emergency: bool = False
    delegate_employee_id: Optional[int] = None

    @field_validator("end_date")
    @classmethod
    def validate_dates(cls, end_date: date, info):
        start_date = info.data.get("start_date")
        if start_date and end_date < start_date:
            raise ValueError("end_date cannot be earlier than start_date")
        return end_date


class LeaveActionRequest(BaseModel):
    action: str = Field(..., pattern="^(APPROVE|REJECT|ESCALATE)$")
    comment: Optional[str] = Field(default="", max_length=500)


class LeaveRecord(BaseModel):
    id: int
    employee_id: int
    employee_name: str
    department: Department
    leave_type: LeaveType
    start_date: date
    end_date: date
    working_days: int
    sandwich_penalty_days: int
    total_days_deducted: float
    status: LeaveStatus
    reason: str
    has_medical_cert: bool
    is_emergency: bool
    requires_hr_approval: bool
    manager_comment: Optional[str] = None
    hr_comment: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class AuditLogEntry(BaseModel):
    id: int
    leave_id: Optional[int] = None
    actor_id: int
    actor_name: str
    actor_role: str
    action_type: str
    details: str
    timestamp: datetime
