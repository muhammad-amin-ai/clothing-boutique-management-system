from fastapi import APIRouter, Depends, Query

from app.api.deps import DbSession, require_roles
from app.models.user import User, UserRole
from app.schemas.audit import AuditLogListResponse, AuditLogRead
from app.services import audit as audit_service

router = APIRouter(prefix="/audit-logs", tags=["Audit logs"])
AuditReader = Depends(require_roles(UserRole.OWNER, UserRole.ADMIN))


@router.get("", response_model=AuditLogListResponse)
def list_audit_logs(
    db: DbSession,
    _: User = AuditReader,
    action: str | None = Query(default=None, max_length=64),
    entity_type: str | None = Query(default=None, max_length=64),
    actor_user_id: int | None = Query(default=None, gt=0),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> AuditLogListResponse:
    logs, total = audit_service.list_logs(
        db,
        action=action,
        entity_type=entity_type,
        actor_user_id=actor_user_id,
        limit=limit,
        offset=offset,
    )
    return AuditLogListResponse(
        items=[AuditLogRead.model_validate(log) for log in logs],
        total=total,
        limit=limit,
        offset=offset,
    )
