from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.audit import AuditLog


def _json_safe(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def record(
    db: Session,
    *,
    actor_user_id: int | None,
    action: str,
    entity_type: str,
    entity_id: int | str | None,
    details: dict[str, Any] | None = None,
    request_id: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        request_id=request_id or db.info.get("request_id"),
        details=_json_safe(details) if details is not None else None,
    )
    db.add(entry)
    return entry


def list_logs(
    db: Session,
    *,
    action: str | None,
    entity_type: str | None,
    actor_user_id: int | None,
    limit: int,
    offset: int,
) -> tuple[list[AuditLog], int]:
    filters = []
    if action:
        filters.append(AuditLog.action == action)
    if entity_type:
        filters.append(AuditLog.entity_type == entity_type)
    if actor_user_id is not None:
        filters.append(AuditLog.actor_user_id == actor_user_id)
    statement = (
        select(AuditLog)
        .options(selectinload(AuditLog.actor))
        .order_by(AuditLog.occurred_at.desc(), AuditLog.id.desc())
        .offset(offset)
        .limit(limit)
    )
    count_statement = select(func.count(AuditLog.id))
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
    total = int(db.scalar(count_statement) or 0)
    return list(db.scalars(statement).all()), total
