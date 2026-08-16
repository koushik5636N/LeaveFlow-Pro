"""
LeaveFlow Pro - Security & Authentication Layer
Provides JWT token lifecycle, password verification, and Role-Based Access Control (RBAC).
"""

from datetime import datetime, timedelta
from typing import List, Optional
import jwt
from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.backend.config import settings
from app.backend.database import get_db_connection, hash_password
from app.backend.models import Role, UserBase

security_bearer = HTTPBearer(auto_error=False)


def create_access_token(user_id: int, email: str, role: Role, expires_delta: Optional[timedelta] = None) -> str:
    """Generates a secure signed JWT token."""
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    payload = {
        "sub": str(user_id),
        "email": email,
        "role": role.value if isinstance(role, Role) else role,
        "exp": expire,
        "iat": datetime.utcnow()
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict:
    """Decodes and validates a JWT token."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has expired. Please re-authenticate."
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token."
        )


def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Security(security_bearer)) -> UserBase:
    """Dependency that retrieves and verifies the authenticated user from the Bearer token."""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization Header. Please log in."
        )

    payload = decode_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed token credentials."
        )

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, full_name, role, department, manager_id, hire_date, is_active FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()

    if not row or not row["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or account is deactivated."
        )

    from datetime import date
    return UserBase(
        id=row["id"],
        email=row["email"],
        full_name=row["full_name"],
        role=Role(row["role"]),
        department=row["department"],
        manager_id=row["manager_id"],
        hire_date=date.fromisoformat(row["hire_date"]),
        is_active=bool(row["is_active"])
    )


def require_roles(allowed_roles: List[Role]):
    """Role-Based Access Control dependency factory."""
    def role_checker(current_user: UserBase = Depends(get_current_user)) -> UserBase:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role in {[r.value for r in allowed_roles]}, but user holds {current_user.role.value}."
            )
        return current_user
    return role_checker
