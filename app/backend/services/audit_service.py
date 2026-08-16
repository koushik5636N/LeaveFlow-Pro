"""
LeaveFlow Pro - Audit Trail Service
Provides immutable audit logging for all leave lifecycle events, actions, and administrative overrides.
"""

from datetime import datetime
from typing import List, Optional
from app.backend.database import get_db_connection
from app.backend.models import AuditLogEntry, UserBase


class AuditService:
    @staticmethod
    def log_action(
        leave_id: Optional[int],
        actor: UserBase,
        action_type: str,
        details: str
    ) -> int:
        """Records an immutable audit event."""
        conn = get_db_connection()
        cursor = conn.cursor()
        now_str = datetime.utcnow().isoformat()

        cursor.execute("""
        INSERT INTO audit_logs (leave_id, actor_id, actor_name, actor_role, action_type, details, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            leave_id,
            actor.id,
            actor.full_name,
            actor.role.value if hasattr(actor.role, "value") else str(actor.role),
            action_type,
            details,
            now_str
        ))

        log_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return log_id

    @staticmethod
    def get_logs(leave_id: Optional[int] = None, limit: int = 50) -> List[dict]:
        """Retrieves recent audit events."""
        conn = get_db_connection()
        cursor = conn.cursor()

        if leave_id:
            cursor.execute("""
            SELECT id, leave_id, actor_id, actor_name, actor_role, action_type, details, timestamp
            FROM audit_logs
            WHERE leave_id = ?
            ORDER BY id DESC
            LIMIT ?
            """, (leave_id, limit))
        else:
            cursor.execute("""
            SELECT id, leave_id, actor_id, actor_name, actor_role, action_type, details, timestamp
            FROM audit_logs
            ORDER BY id DESC
            LIMIT ?
            """, (limit,))

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
