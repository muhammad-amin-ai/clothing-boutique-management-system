from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import CurrentUser, DbSession, require_roles
from app.models.user import UserRole
from app.schemas.pos import POSCheckoutRequest, POSCheckoutResponse
from app.services import pos as pos_service

router = APIRouter(prefix="/pos", tags=["pos"])

POSRoles = require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER, UserRole.STAFF)


@router.post("/checkout", response_model=POSCheckoutResponse, status_code=status.HTTP_201_CREATED)
def pos_checkout(
    request: POSCheckoutRequest,
    db: DbSession,
    current_user: Annotated[CurrentUser, Depends(POSRoles)],
) -> POSCheckoutResponse:
    return pos_service.pos_checkout(db, request, current_user.id)
