from fastapi import APIRouter, Depends, status
from sqlalchemy import select

from app.api.deps import AppSettings, CurrentUser, DbSession, require_roles
from app.core.security import create_access_token
from app.models.user import User, UserRole
from app.schemas.auth import (
    LoginRequest,
    MessageResponse,
    OwnerSetupRequest,
    TokenResponse,
    UserCreate,
    UserRead,
    UserUpdate,
)
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])
users_router = APIRouter(prefix="/users", tags=["Users"])


@router.post("/setup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def setup_owner(request: OwnerSetupRequest, db: DbSession, settings: AppSettings) -> TokenResponse:
    user = auth_service.create_owner(db, request)
    return _token_response(user, settings)


@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest, db: DbSession, settings: AppSettings) -> TokenResponse:
    user = auth_service.authenticate(db, request)
    return _token_response(user, settings)


@router.get("/me", response_model=UserRead)
def me(current_user: CurrentUser) -> User:
    return current_user


@router.post("/logout", response_model=MessageResponse)
def logout(current_user: CurrentUser) -> MessageResponse:
    # Access tokens are short-lived and intentionally stateless. Logout clears the
    # token in the client; the backend still requires a valid token for this call.
    return MessageResponse(message="Logged out successfully.")


@users_router.get("", response_model=list[UserRead])
def list_users(
    db: DbSession,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMIN)),
) -> list[User]:
    return list(db.scalars(select(User).order_by(User.created_at, User.id)).all())


@users_router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(
    request: UserCreate,
    db: DbSession,
    current_user: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMIN)),
) -> User:
    if request.role == UserRole.OWNER and current_user.role != UserRole.OWNER:
        from app.core.exceptions import ForbiddenError

        raise ForbiddenError("Only the owner can create another owner.")
    if current_user.role == UserRole.ADMIN and request.role in {UserRole.OWNER, UserRole.ADMIN}:
        from app.core.exceptions import ForbiddenError

        raise ForbiddenError("Admins can create Manager and Staff users only.")
    return auth_service.create_user(db, request, current_user.id)


@users_router.put("/{user_id}", response_model=UserRead)
def update_user(
    user_id: int,
    request: UserUpdate,
    db: DbSession,
    current_user: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMIN)),
) -> User:
    return auth_service.update_user(db, user_id, request, current_user)


def _token_response(user: User, settings) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user_id=user.id, role=user.role.value, settings=settings),
        expires_in=settings.access_token_expire_minutes * 60,
        user=user,
    )
