from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.business_profile import BusinessProfile
from app.schemas.business_profile import BusinessProfileUpdate
from app.services import audit as audit_service

PROFILE_ID = 1


def get_profile(db: Session) -> BusinessProfile | None:
    return db.scalar(select(BusinessProfile).where(BusinessProfile.id == PROFILE_ID))


def update_profile(db: Session, request: BusinessProfileUpdate, updated_by_id: int) -> BusinessProfile:
    profile = get_profile(db)
    before = {field: getattr(profile, field) for field in request.model_dump()} if profile is not None else None
    values = request.model_dump()
    if profile is None:
        profile = BusinessProfile(id=PROFILE_ID, **values)
        db.add(profile)
    else:
        for field, value in values.items():
            setattr(profile, field, value)
    audit_service.record(
        db,
        actor_user_id=updated_by_id,
        action="business_profile.updated",
        entity_type="business_profile",
        entity_id=profile.id,
        details={"before": before, "after": values},
    )
    db.commit()
    db.refresh(profile)
    return profile
