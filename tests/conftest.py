"""
LeaveFlow Pro - Test Fixtures & In-Memory Database Configuration
"""

import os
import sys
import tempfile
import pytest
from fastapi.testclient import TestClient

# Ensure project root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.backend.config import settings
from app.backend.database import init_db, seed_db
from app.backend.main import app
from app.backend.models import Role, UserBase
from app.backend.security import create_access_token


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Sets up a clean temporary SQLite database for testing."""
    temp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    temp_db_path = temp_db.name
    temp_db.close()

    settings.DATABASE_PATH = temp_db_path
    init_db()
    seed_db(force=True)

    yield

    if os.path.exists(temp_db_path):
        try:
            os.remove(temp_db_path)
        except Exception:
            pass


@pytest.fixture
def client():
    """FastAPI TestClient fixture."""
    with TestClient(app) as c:
        yield c


@pytest.fixture
def employee_token():
    """Token for Sarah Chen (Senior Dev, regular employee)."""
    return create_access_token(user_id=4, email="sarah@tactive.io", role=Role.EMPLOYEE)


@pytest.fixture
def probation_employee_token():
    """Token for Alex Patel (Junior Dev on 45-day probation)."""
    return create_access_token(user_id=5, email="alex.probation@tactive.io", role=Role.EMPLOYEE)


@pytest.fixture
def manager_token():
    """Token for David Miller (Engineering Manager)."""
    return create_access_token(user_id=3, email="manager@tactive.io", role=Role.MANAGER)


@pytest.fixture
def hr_token():
    """Token for Elena Rostova (HR Admin)."""
    return create_access_token(user_id=2, email="hr@tactive.io", role=Role.HR_ADMIN)


@pytest.fixture
def vp_token():
    """Token for Marcus Vance (VP Executive)."""
    return create_access_token(user_id=1, email="vp@tactive.io", role=Role.VP_EXECUTIVE)
