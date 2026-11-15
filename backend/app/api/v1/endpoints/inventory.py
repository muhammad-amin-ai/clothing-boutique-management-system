from fastapi import APIRouter, Depends, Query, status

from app.api.deps import CurrentUser, DbSession, require_roles
from app.models.inventory import StockMovement
from app.models.user import User, UserRole
from app.schemas.inventory import (
    InventoryDashboardRead,
    InventoryItemDetailRead,
    InventoryItemRead,
    InventoryListResponse,
    StockMovementCreate,
    StockMovementRead,
)
from app.services import inventory as inventory_service

router = APIRouter(prefix="/inventory", tags=["Inventory"])
InventoryManager = Depends(require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))


@router.get("/dashboard", response_model=InventoryDashboardRead)
def inventory_dashboard(db: DbSession, _: CurrentUser) -> dict[str, int]:
    return inventory_service.dashboard(db)


@router.get("", response_model=InventoryListResponse)
def list_inventory(
    db: DbSession,
    _: CurrentUser,
    search: str | None = Query(default=None, max_length=100),
    department: str | None = Query(default=None, pattern="^(women|men)$"),
    category_id: int | None = Query(default=None, gt=0),
    is_active: bool | None = None,
    low_stock: bool = False,
    out_of_stock: bool = False,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> InventoryListResponse:
    items, total = inventory_service.list_inventory(
        db, search, department, category_id, is_active, low_stock, out_of_stock, limit, offset
    )
    return InventoryListResponse(
        items=[InventoryItemRead.model_validate(item) for item in items], total=total, limit=limit, offset=offset
    )


@router.get("/{variant_id}", response_model=InventoryItemDetailRead)
def inventory_detail(variant_id: int, db: DbSession, _: CurrentUser) -> dict:
    return inventory_service.get_detail(db, variant_id)


@router.get("/{variant_id}/movements", response_model=list[StockMovementRead])
def list_movements(variant_id: int, db: DbSession, _: CurrentUser) -> list[StockMovement]:
    return inventory_service.list_movements(db, variant_id)


@router.post("/{variant_id}/movements", response_model=StockMovementRead, status_code=status.HTTP_201_CREATED)
def post_movement(
    variant_id: int,
    request: StockMovementCreate,
    db: DbSession,
    current_user: User = InventoryManager,
) -> StockMovement:
    return inventory_service.post_movement(db, variant_id, request, current_user.id)
