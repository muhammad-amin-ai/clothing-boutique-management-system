from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
)
from app.core.security import hash_password, verify_password
from app.models.user import User, UserRole
from app.schemas.auth import LoginRequest, OwnerSetupRequest, UserCreate, UserUpdate
from app.services import audit as audit_service


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == normalize_email(email)))


def create_owner(db: Session, request: OwnerSetupRequest) -> User:
    if db.scalar(select(func.count(User.id))) != 0:
        raise ConflictError("Initial owner setup has already been completed.")
    user = User(
        email=normalize_email(str(request.email)),
        owner_setup_slot=1,
        full_name=request.full_name.strip(),
        password_hash=hash_password(request.password),
        role=UserRole.OWNER,
    )
    db.add(user)
    db.flush()
    audit_service.record(
        db,
        actor_user_id=user.id,
        action="user.created",
        entity_type="user",
        entity_id=user.id,
        details={"email": user.email, "role": user.role.value, "is_active": user.is_active, "initial_setup": True},
    )
    db.commit()
    db.refresh(user)
    return user


def create_user(db: Session, request: UserCreate, actor_user_id: int) -> User:
    email = normalize_email(str(request.email))
    if get_user_by_email(db, email) is not None:
        raise ConflictError("A user with this email already exists.")
    user = User(
        email=email,
        full_name=request.full_name.strip(),
        password_hash=hash_password(request.password),
        role=request.role,
    )
    db.add(user)
    db.flush()
    audit_service.record(
        db,
        actor_user_id=actor_user_id,
        action="user.created",
        entity_type="user",
        entity_id=user.id,
        details={"email": user.email, "role": user.role.value, "is_active": user.is_active},
    )
    db.commit()
    db.refresh(user)
    return user


def update_user(db: Session, user_id: int, request: UserUpdate, actor: User) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.")
    if user.id == actor.id and (request.role != actor.role or not request.is_active):
        raise ForbiddenError("You cannot remove your own current access.")
    if actor.role == UserRole.ADMIN and request.role in {UserRole.OWNER, UserRole.ADMIN}:
        raise ForbiddenError("Admins can manage Manager and Staff users only.")
    if actor.role == UserRole.ADMIN and user.role in {UserRole.OWNER, UserRole.ADMIN}:
        raise ForbiddenError("Admins cannot modify Owner or Admin users.")
    if user.role == UserRole.OWNER and (request.role != UserRole.OWNER or not request.is_active):
        active_owner_count = (
            db.scalar(select(func.count(User.id)).where(User.role == UserRole.OWNER, User.is_active.is_(True))) or 0
        )
        if active_owner_count <= 1:
            raise ForbiddenError("The last active owner cannot be deactivated or demoted.")
    before = {"full_name": user.full_name, "role": user.role.value, "is_active": user.is_active}
    user.full_name = request.full_name.strip()
    user.role = request.role
    user.is_active = request.is_active
    audit_service.record(
        db,
        actor_user_id=actor.id,
        action="user.updated",
        entity_type="user",
        entity_id=user.id,
        details={
            "before": before,
            "after": {"full_name": user.full_name, "role": user.role.value, "is_active": user.is_active},
        },
    )
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, request: LoginRequest) -> User:
    user = get_user_by_email(db, str(request.email))
    if user is None or not user.is_active or not verify_password(request.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password.")
    user.last_login_at = datetime.now(UTC).replace(tzinfo=None)
    db.commit()
    db.refresh(user)
    return user
