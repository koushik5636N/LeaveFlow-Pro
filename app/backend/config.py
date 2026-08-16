"""
LeaveFlow Pro - Configuration & Enterprise Policy Constants
"""

import os


class Settings:
    PROJECT_NAME: str = "LeaveFlow Pro"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "tactive-super-secure-production-jwt-key-2026")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Database
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", "leaveflow.db")

    # Policy Parameters
    SANDWICH_RULE_ENABLED: bool = True
    MIN_DEPARTMENT_CAPACITY_PERCENT: float = 70.0  # At least 70% must be present
    PROBATION_PERIOD_DAYS: int = 90
    PROBATION_MAX_MONTHLY_ACCRUAL: float = 1.0  # Max 1 day/month during probation
    ADVANCE_NOTICE_MIN_DAYS_FOR_LONG_LEAVE: int = 5  # 5 business days notice for >3 days
    LONG_LEAVE_THRESHOLD_DAYS: int = 3  # Leaves > 3 days require secondary HR/VP approval
    SICK_LEAVE_DOC_THRESHOLD_DAYS: int = 2  # Sick leaves > 2 days require medical certificate


settings = Settings()
