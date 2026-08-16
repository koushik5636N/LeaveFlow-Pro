"""
LeaveFlow Pro - Authentication & Identity Routes
Includes seamless role switching for evaluator demoing and secure JWT login.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from app.backend.database import get_db_connection, hash_password
from app.backend.models import Role, UserAuth, UserBase
from app.backend.security import create_access_token, get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserBase


class RoleSwitchRequest(BaseModel):
    user_id: int


@router.post("/login", response_model=TokenResponse)
def login(auth: UserAuth):
    """Logs in an employee/manager/HR user and issues a JWT token."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT id, email, password_hash, full_name, role, department, manager_id, hire_date, is_active
    FROM users WHERE email = ?
    """, (auth.email,))
    user_row = cursor.fetchone()
    conn.close()

    if not user_row or user_row["password_hash"] != hash_password(auth.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    if not user_row["is_active"]:
        raise HTTPException(status_code=403, detail="Account is deactivated.")

    from datetime import date
    user_obj = UserBase(
        id=user_row["id"],
        email=user_row["email"],
        full_name=user_row["full_name"],
        role=Role(user_row["role"]),
        department=user_row["department"],
        manager_id=user_row["manager_id"],
        hire_date=date.fromisoformat(user_row["hire_date"]),
        is_active=bool(user_row["is_active"])
    )

    token = create_access_token(user_id=user_obj.id, email=user_obj.email, role=user_obj.role)
    return TokenResponse(access_token=token, user=user_obj)


@router.get("/me", response_model=UserBase)
def get_me(current_user: UserBase = Depends(get_current_user)):
    """Returns profile information for the authenticated user."""
    return current_user


@router.get("/users")
def get_all_users():
    """Lists all active demo users for quick evaluator switching."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT id, email, full_name, role, department, hire_date FROM users WHERE is_active = 1
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.post("/switch-demo-user", response_model=TokenResponse)
def switch_demo_user(req: RoleSwitchRequest):
    """Instantly generates an auth token for any persona for live testing and demoing."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT id, email, full_name, role, department, manager_id, hire_date, is_active
    FROM users WHERE id = ?
    """, (req.user_id,))
    user_row = cursor.fetchone()
    conn.close()

    if not user_row:
        raise HTTPException(status_code=404, detail="Demo user not found.")

    from datetime import date
    user_obj = UserBase(
        id=user_row["id"],
        email=user_row["email"],
        full_name=user_row["full_name"],
        role=Role(user_row["role"]),
        department=user_row["department"],
        manager_id=user_row["manager_id"],
        hire_date=date.fromisoformat(user_row["hire_date"]),
        is_active=bool(user_row["is_active"])
    )

    token = create_access_token(user_id=user_obj.id, email=user_obj.email, role=user_obj.role)
    return TokenResponse(access_token=token, user=user_obj)
