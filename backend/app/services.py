from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import AuditLog, User


def audit(
    db: Session,
    *,
    action: str,
    resource_type: str,
    actor: User | None = None,
    resource_id: str | None = None,
    outcome: str = "success",
    ip_address: str | None = None,
    reason: str | None = None,
) -> None:
    db.add(
        AuditLog(
            actor_user_id=actor.id if actor else None,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            outcome=outcome,
            ip_address=ip_address,
            reason=reason,
            created_at=datetime.now(timezone.utc),
        )
    )

