from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import CurrentUser, DbSession, require_roles
from app.models.user import User, UserRole
from app.schemas.sales import SaleCreate, SaleListResponse, SaleRead
from app.services import sales as sales_service

router = APIRouter(prefix="/sales", tags=["Sales"])
SalesManager = Annotated[User, Depends(require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))]


@router.get("", response_model=SaleListResponse)
def list_sales(
    db: DbSession,
    _: CurrentUser,
    customer_id: int | None = Query(default=None, gt=0),
    search: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> SaleListResponse:
    sales, total = sales_service.list_sales(db, customer_id, search, limit, offset)
    return SaleListResponse(
        items=[SaleRead.model_validate(sales_service.sale_read(sale)) for sale in sales],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{sale_id}", response_model=SaleRead)
def get_sale(sale_id: int, db: DbSession, _: CurrentUser) -> dict:
    return sales_service.sale_read(sales_service.get_sale(db, sale_id))


@router.post("", response_model=SaleRead, status_code=status.HTTP_201_CREATED)
def create_sale(request: SaleCreate, db: DbSession, current_user: SalesManager) -> dict:
    sale = sales_service.create_sale(db, request, current_user.id)
    return sales_service.sale_read(sale)
