from fastapi import APIRouter, Depends

from app.api.deps import CurrentUser, DbSession, require_roles
from app.core.exceptions import NotFoundError
from app.models.business_profile import BusinessProfile
from app.models.user import User, UserRole
from app.schemas.business_profile import BusinessProfileRead, BusinessProfileUpdate
from app.services import business_profile as business_profile_service

router = APIRouter(prefix="/business-profile", tags=["Business Profile"])


@router.get("", response_model=BusinessProfileRead)
def get_business_profile(db: DbSession, _: CurrentUser) -> BusinessProfile:
    profile = business_profile_service.get_profile(db)
    if profile is None:
        raise NotFoundError("Business profile has not been configured.")
    return profile


@router.put("", response_model=BusinessProfileRead)
def update_business_profile(
    request: BusinessProfileUpdate,
    db: DbSession,
    current_user: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMIN)),
) -> BusinessProfile:
    return business_profile_service.update_profile(db, request, current_user.id)
