from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import CurrentUser, DbSession, require_roles
from app.models.supplier import Supplier
from app.models.user import User, UserRole
from app.schemas.purchasing import (
    PurchaseCreate,
    PurchaseListResponse,
    PurchaseRead,
    SupplierCreate,
    SupplierRead,
    SupplierUpdate,
)
from app.services import purchasing as purchasing_service

router = APIRouter(tags=["Purchasing"])
PurchasingManager = Annotated[User, Depends(require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))]


@router.get("/suppliers", response_model=list[SupplierRead])
def list_suppliers(db: DbSession, _: CurrentUser, include_inactive: bool = False) -> list[Supplier]:
    return list(purchasing_service.list_suppliers(db, include_inactive))


@router.post("/suppliers", response_model=SupplierRead, status_code=status.HTTP_201_CREATED)
def create_supplier(request: SupplierCreate, db: DbSession, _: PurchasingManager) -> Supplier:
    return purchasing_service.create_supplier(db, request)


@router.get("/suppliers/{supplier_id}", response_model=SupplierRead)
def get_supplier(supplier_id: int, db: DbSession, _: CurrentUser) -> Supplier:
    return purchasing_service.get_supplier(db, supplier_id)


@router.put("/suppliers/{supplier_id}", response_model=SupplierRead)
def update_supplier(supplier_id: int, request: SupplierUpdate, db: DbSession, _: PurchasingManager) -> Supplier:
    return purchasing_service.update_supplier(db, supplier_id, request)


@router.get("/suppliers/{supplier_id}/purchases", response_model=PurchaseListResponse)
def supplier_history(
    supplier_id: int,
    db: DbSession,
    _: CurrentUser,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> PurchaseListResponse:
    purchasing_service.get_supplier(db, supplier_id)
    purchases, total = purchasing_service.list_purchases(db, supplier_id, None, limit, offset)
    return PurchaseListResponse(
        items=[PurchaseRead.model_validate(purchasing_service.purchase_read(purchase)) for purchase in purchases],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/purchases", response_model=PurchaseListResponse)
def list_purchases(
    db: DbSession,
    _: CurrentUser,
    supplier_id: int | None = Query(default=None, gt=0),
    search: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> PurchaseListResponse:
    purchases, total = purchasing_service.list_purchases(db, supplier_id, search, limit, offset)
    return PurchaseListResponse(
        items=[PurchaseRead.model_validate(purchasing_service.purchase_read(purchase)) for purchase in purchases],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/purchases/{purchase_id}", response_model=PurchaseRead)
def get_purchase(purchase_id: int, db: DbSession, _: CurrentUser) -> dict:
    return purchasing_service.purchase_read(purchasing_service.get_purchase(db, purchase_id))


@router.post("/purchases", response_model=PurchaseRead, status_code=status.HTTP_201_CREATED)
def create_purchase(request: PurchaseCreate, db: DbSession, current_user: PurchasingManager) -> dict:
    return purchasing_service.purchase_read(purchasing_service.create_purchase(db, request, current_user.id))
