"""
LeaveFlow Pro - Database Layer & Seed Engine
Provides SQLite connection management, table initialization, and realistic seed data.
"""

import sqlite3
from datetime import date, datetime, timedelta
import hashlib
from typing import Optional
from app.backend.config import settings


def hash_password(password: str) -> str:
    """PBKDF2 SHA256 password hasher."""
    salt = b"leaveflow_salt_2026"
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000).hex()


def get_db_connection():
    """Returns a SQLite connection with foreign keys and row factory enabled."""
    conn = sqlite3.connect(settings.DATABASE_PATH, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db():
    """Initializes the relational database schema."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        full_name TEXT NOT NULL,
        role TEXT NOT NULL, -- EMPLOYEE, MANAGER, HR_ADMIN, VP_EXECUTIVE
        department TEXT NOT NULL, -- ENGINEERING, PRODUCT, SALES, etc.
        manager_id INTEGER,
        hire_date TEXT NOT NULL,
        is_active INTEGER DEFAULT 1,
        FOREIGN KEY (manager_id) REFERENCES users (id)
    );

    CREATE TABLE IF NOT EXISTS leave_balances (
        employee_id INTEGER PRIMARY KEY,
        paid_annual_balance REAL DEFAULT 18.0,
        sick_leave_balance REAL DEFAULT 10.0,
        comp_off_balance REAL DEFAULT 2.0,
        unpaid_leave_count REAL DEFAULT 0.0,
        FOREIGN KEY (employee_id) REFERENCES users (id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS leave_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id INTEGER NOT NULL,
        leave_type TEXT NOT NULL,
        start_date TEXT NOT NULL,
        end_date TEXT NOT NULL,
        working_days INTEGER NOT NULL,
        sandwich_penalty_days INTEGER DEFAULT 0,
        total_days_deducted REAL NOT NULL,
        status TEXT NOT NULL, -- DRAFT, PENDING_MANAGER, PENDING_HR, APPROVED, REJECTED, CANCELLED, AUTO_ESCALATED
        reason TEXT NOT NULL,
        has_medical_cert INTEGER DEFAULT 0,
        is_emergency INTEGER DEFAULT 0,
        requires_hr_approval INTEGER DEFAULT 0,
        manager_comment TEXT,
        hr_comment TEXT,
        delegate_employee_id INTEGER,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (employee_id) REFERENCES users (id),
        FOREIGN KEY (delegate_employee_id) REFERENCES users (id)
    );

    CREATE TABLE IF NOT EXISTS blackout_periods (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        department TEXT NOT NULL,
        start_date TEXT NOT NULL,
        end_date TEXT NOT NULL,
        reason TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        leave_id INTEGER,
        actor_id INTEGER NOT NULL,
        actor_name TEXT NOT NULL,
        actor_role TEXT NOT NULL,
        action_type TEXT NOT NULL,
        details TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        FOREIGN KEY (leave_id) REFERENCES leave_requests (id) ON DELETE SET NULL,
        FOREIGN KEY (actor_id) REFERENCES users (id)
    );

    CREATE INDEX IF NOT EXISTS idx_leave_emp ON leave_requests (employee_id);
    CREATE INDEX IF NOT EXISTS idx_leave_dates ON leave_requests (start_date, end_date);
    CREATE INDEX IF NOT EXISTS idx_leave_status ON leave_requests (status);
    CREATE INDEX IF NOT EXISTS idx_audit_leave ON audit_logs (leave_id);
    """)

    conn.commit()
    conn.close()


def seed_db(force: bool = False):
    """Seeds the database with realistic organizational hierarchy and scenarios."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) as count FROM users")
    if cursor.fetchone()["count"] > 0 and not force:
        conn.close()
        return

    # Clear existing if force
    if force:
        cursor.executescript("""
        DELETE FROM audit_logs;
        DELETE FROM leave_requests;
        DELETE FROM blackout_periods;
        DELETE FROM leave_balances;
        DELETE FROM users;
        """)

    default_pw = hash_password("password123")
    today = date.today()

    # Create Org Hierarchy
    # 1. Marcus Vance (VP_EXECUTIVE)
    # 2. Elena Rostova (HR_ADMIN)
    # 3. David Miller (MANAGER - Engineering)
    # 4. Sarah Chen (EMPLOYEE - Engineering, Senior dev, hired 2 years ago)
    # 5. Alex Patel (EMPLOYEE - Engineering, Junior dev on probation, hired 45 days ago)
    # 6. Maya Lin (EMPLOYEE - Engineering, mid dev, hired 1 year ago)
    # 7. Jordan Hayes (EMPLOYEE - Product, hired 1 year ago)

    users_data = [
        (1, "vp@tactive.io", default_pw, "Marcus Vance", "VP_EXECUTIVE", "ENGINEERING", None, (today - timedelta(days=1500)).isoformat()),
        (2, "hr@tactive.io", default_pw, "Elena Rostova", "HR_ADMIN", "PEOPLE_OPS", 1, (today - timedelta(days=1000)).isoformat()),
        (3, "manager@tactive.io", default_pw, "David Miller", "MANAGER", "ENGINEERING", 1, (today - timedelta(days=800)).isoformat()),
        (4, "sarah@tactive.io", default_pw, "Sarah Chen", "EMPLOYEE", "ENGINEERING", 3, (today - timedelta(days=600)).isoformat()),
        (5, "alex.probation@tactive.io", default_pw, "Alex Patel (Probation)", "EMPLOYEE", "ENGINEERING", 3, (today - timedelta(days=45)).isoformat()),
        (6, "maya@tactive.io", default_pw, "Maya Lin", "EMPLOYEE", "ENGINEERING", 3, (today - timedelta(days=365)).isoformat()),
        (7, "jordan@tactive.io", default_pw, "Jordan Hayes", "EMPLOYEE", "PRODUCT", 1, (today - timedelta(days=400)).isoformat()),
    ]

    cursor.executemany("""
    INSERT INTO users (id, email, password_hash, full_name, role, department, manager_id, hire_date)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, users_data)

    # Initial Balances
    balances_data = [
        (1, 25.0, 12.0, 0.0, 0.0),
        (2, 20.0, 10.0, 1.0, 0.0),
        (3, 18.0, 10.0, 3.0, 0.0),
        (4, 14.0, 8.0, 2.0, 0.0),   # Sarah Chen
        (5, 1.5, 5.0, 0.0, 0.0),    # Alex Patel on probation (1.5 days accrued)
        (6, 12.0, 9.0, 1.0, 0.0),   # Maya Lin
        (7, 16.0, 10.0, 0.0, 0.0),  # Jordan Hayes
    ]

    cursor.executemany("""
    INSERT INTO leave_balances (employee_id, paid_annual_balance, sick_leave_balance, comp_off_balance, unpaid_leave_count)
    VALUES (?, ?, ?, ?, ?)
    """, balances_data)

    # Blackout Period: Upcoming Product Launch Freeze (Next month 1st to 5th)
    next_month_freeze_start = (today.replace(day=1) + timedelta(days=32)).replace(day=1)
    next_month_freeze_end = next_month_freeze_start + timedelta(days=4)

    cursor.execute("""
    INSERT INTO blackout_periods (title, department, start_date, end_date, reason)
    VALUES (?, ?, ?, ?, ?)
    """, (
        "Q3 Major Release Blackout",
        "ENGINEERING",
        next_month_freeze_start.isoformat(),
        next_month_freeze_end.isoformat(),
        "Mandatory engineering code freeze and deployment support"
    ))

    # Existing Sample Leave Request
    # Maya Lin has an approved leave 2 weeks from now (takes 1 engineer out of 3, keeping capacity at 66% if another applies)
    sample_start = today + timedelta(days=14)
    sample_end = sample_start + timedelta(days=1)
    now_str = datetime.now().isoformat()

    cursor.execute("""
    INSERT INTO leave_requests (
        employee_id, leave_type, start_date, end_date, working_days, sandwich_penalty_days,
        total_days_deducted, status, reason, has_medical_cert, is_emergency, requires_hr_approval,
        manager_comment, hr_comment, created_at, updated_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        6, "PAID_ANNUAL", sample_start.isoformat(), sample_end.isoformat(), 2, 0, 2.0,
        "APPROVED", "Family function", 0, 0, 0, "Approved, coverage arranged with Sarah", None,
        now_str, now_str
    ))

    leave_id = cursor.lastrowid
    cursor.execute("""
    INSERT INTO audit_logs (leave_id, actor_id, actor_name, actor_role, action_type, details, timestamp)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        leave_id, 3, "David Miller", "MANAGER", "APPROVAL",
        "Leave request approved for Maya Lin (2 working days)", now_str
    ))

    conn.commit()
    conn.close()
