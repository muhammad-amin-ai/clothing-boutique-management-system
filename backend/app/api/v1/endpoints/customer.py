from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import CurrentUser, DbSession, require_roles
from app.models.user import User, UserRole
from app.schemas.customer import (
    CustomerCreate,
    CustomerDetailRead,
    CustomerListResponse,
    CustomerRead,
    CustomerUpdate,
)
from app.services.customer import (
    create_customer,
    customer_detail_read,
    get_customer,
    get_walk_in_customer,
    list_customers,
    update_customer,
)

router = APIRouter(prefix="/customers", tags=["customers"])
CanManageCustomers = Annotated[User, Depends(require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))]


@router.get("", response_model=CustomerListResponse)
def read_customers(
    db: DbSession,
    _current_user: CurrentUser,
    search: str | None = Query(default=None, max_length=160),
    include_inactive: bool = False,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    customers, total = list_customers(db, search, include_inactive, limit, offset)
    return {"items": customers, "total": total, "limit": limit, "offset": offset}


@router.get("/walk-in", response_model=CustomerDetailRead)
def read_walk_in_customer(db: DbSession, _current_user: CurrentUser):
    return customer_detail_read(get_walk_in_customer(db))


@router.post("", response_model=CustomerRead, status_code=status.HTTP_201_CREATED)
def create_customer_endpoint(db: DbSession, current_user: CanManageCustomers, request: CustomerCreate):
    return create_customer(db, request, current_user.id)


@router.get("/{customer_id}", response_model=CustomerDetailRead)
def read_customer(customer_id: int, db: DbSession, _current_user: CurrentUser):
    return customer_detail_read(get_customer(db, customer_id))


@router.put("/{customer_id}", response_model=CustomerRead)
def update_customer_endpoint(
    customer_id: int, db: DbSession, _current_user: CanManageCustomers, request: CustomerUpdate
):
    return update_customer(db, customer_id, request)
