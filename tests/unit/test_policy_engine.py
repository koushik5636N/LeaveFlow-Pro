"""
LeaveFlow Pro - Policy Engine Unit Test Suite
Validates core business rules, edge cases, Sandwich Rule, probation, and notice periods.
"""

from datetime import date, timedelta
import pytest
from app.backend.models import Department, LeaveType, Role, UserBase
from app.backend.services.policy_engine import PolicyEngine


@pytest.fixture
def senior_dev():
    return UserBase(
        id=4,
        email="sarah@tactive.io",
        full_name="Sarah Chen",
        role=Role.EMPLOYEE,
        department=Department.ENGINEERING,
        manager_id=3,
        hire_date=date.today() - timedelta(days=600),
        is_active=True
    )


@pytest.fixture
def probation_dev():
    return UserBase(
        id=5,
        email="alex.probation@tactive.io",
        full_name="Alex Patel",
        role=Role.EMPLOYEE,
        department=Department.ENGINEERING,
        manager_id=3,
        hire_date=date.today() - timedelta(days=45),  # 45 days tenure (<90 days)
        is_active=True
    )


class TestWorkingDaysCalculation:
    def test_single_weekday(self):
        # Tuesday
        tuesday = date(2026, 9, 8)
        assert PolicyEngine.calculate_working_days(tuesday, tuesday) == 1

    def test_full_work_week(self):
        # Mon to Fri
        mon = date(2026, 9, 7)
        fri = date(2026, 9, 11)
        assert PolicyEngine.calculate_working_days(mon, fri) == 5

    def test_weekend_only_span(self):
        # Sat to Sun
        sat = date(2026, 9, 12)
        sun = date(2026, 9, 13)
        assert PolicyEngine.calculate_working_days(sat, sun) == 0


class TestSandwichRuleEngine:
    def test_friday_to_monday_sandwich_penalty(self, senior_dev):
        """
        Friday to Monday spans 4 days (Fri, Sat, Sun, Mon).
        Working days = 2 (Fri, Mon).
        Sandwich penalty = 2 weekend days (Sat, Sun).
        Total deduction = 4.0 days.
        """
        fri = date(2026, 9, 11)
        mon = date(2026, 9, 14)
        result = PolicyEngine.evaluate_sandwich_rule(
            employee_id=senior_dev.id,
            leave_type=LeaveType.PAID_ANNUAL,
            start_date=fri,
            end_date=mon
        )
        assert result.is_sandwich_applied is True
        assert result.working_days == 2
        assert result.weekend_days_penalized == 2
        assert result.total_deduction_days == 4.0

    def test_sick_leave_is_exempt_from_sandwich(self, senior_dev):
        """Sick leaves should NOT be penalized with weekend sandwich days."""
        fri = date(2026, 9, 11)
        mon = date(2026, 9, 14)
        result = PolicyEngine.evaluate_sandwich_rule(
            employee_id=senior_dev.id,
            leave_type=LeaveType.SICK_LEAVE,
            start_date=fri,
            end_date=mon
        )
        assert result.is_sandwich_applied is False
        assert result.working_days == 2
        assert result.weekend_days_penalized == 0
        assert result.total_deduction_days == 2.0


class TestProbationPeriodRules:
    def test_probation_overrun_rejected(self, probation_dev):
        """Employee in 45-day probation attempting 3 days annual leave must be flagged."""
        start = date.today() + timedelta(days=10)
        end = start + timedelta(days=2)  # 3 days
        result = PolicyEngine.evaluate_leave_request(
            user=probation_dev,
            leave_type=LeaveType.PAID_ANNUAL,
            start_date=start,
            end_date=end
        )
        assert result.is_eligible is False
        assert any("Probation Policy" in v for v in result.violations)


class TestSickLeaveDocumentationRule:
    def test_sick_leave_exceeding_two_days_without_cert_fails(self, senior_dev):
        """Sick leave > 2 days without medical certificate must be rejected."""
        start = date.today() + timedelta(days=2)
        end = start + timedelta(days=3)  # 4 days
        result = PolicyEngine.evaluate_leave_request(
            user=senior_dev,
            leave_type=LeaveType.SICK_LEAVE,
            start_date=start,
            end_date=end,
            has_medical_cert=False
        )
        assert result.is_eligible is False
        assert any("Medical certificate is mandatory" in v for v in result.violations)

    def test_sick_leave_exceeding_two_days_with_cert_passes(self, senior_dev):
        """Sick leave > 2 days with medical certificate must pass."""
        start = date.today() + timedelta(days=2)
        end = start + timedelta(days=3)  # 4 days
        result = PolicyEngine.evaluate_leave_request(
            user=senior_dev,
            leave_type=LeaveType.SICK_LEAVE,
            start_date=start,
            end_date=end,
            has_medical_cert=True
        )
        assert result.is_eligible is True

    def test_emergency_sick_leave_without_cert_passes_with_grace_warning(self, senior_dev):
        """Emergency sick leave > 2 days without immediate cert must pass with 72h grace warning."""
        start = date.today() + timedelta(days=2)
        end = start + timedelta(days=3)
        result = PolicyEngine.evaluate_leave_request(
            user=senior_dev,
            leave_type=LeaveType.SICK_LEAVE,
            start_date=start,
            end_date=end,
            has_medical_cert=False,
            is_emergency=True
        )
        assert result.is_eligible is True
        assert any("Emergency Sick Leave Grace Window" in w for w in result.warnings)


class TestMultiTierEscalationTriggers:
    def test_leave_greater_than_three_days_requires_hr_escalation(self, senior_dev):
        """Leaves > 3 working days must trigger multi-tier escalation."""
        mon = date(2026, 9, 21)
        fri = date(2026, 9, 25)  # 5 working days (Mon to Fri)
        result = PolicyEngine.evaluate_leave_request(
            user=senior_dev,
            leave_type=LeaveType.PAID_ANNUAL,
            start_date=mon,
            end_date=fri
        )
        assert result.requires_hr_escalation is True
        assert any("exceeds 3 days" in r for r in result.escalation_reasons)
