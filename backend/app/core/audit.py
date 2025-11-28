from sqlalchemy.orm import Session
from app.models.audit import AuditLog

def create_audit_log(db: Session, action: str, details: str, user_id: int = None, ip_address: str = None):
    log = AuditLog(
        user_id=user_id,
        action=action,
        details=details,
        ip_address=ip_address
    )
    db.add(log)
    db.commit()
