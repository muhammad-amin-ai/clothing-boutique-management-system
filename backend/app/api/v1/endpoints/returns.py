from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import CurrentUser, DbSession, require_roles
from app.models.user import UserRole
from app.schemas.sale_return import (
    SaleReturnCreate,
    SaleReturnItemRead,
    SaleReturnListResponse,
    SaleReturnRead,
)
from app.services import sale_return as return_service

router = APIRouter(prefix="/returns", tags=["returns"])

ReturnWriteRoles = require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER, UserRole.STAFF)


def _serialize_return(ret) -> SaleReturnRead:
    items = []
    for item in ret.items:
        items.append(
            SaleReturnItemRead(
                id=item.id,
                sale_return_id=item.sale_return_id,
                sale_item_id=item.sale_item_id,
                variant_id=item.variant_id,
                quantity=item.quantity,
                unit_price=item.unit_price,
                refund_amount=item.refund_amount,
                restock=item.restock,
                variant_sku=item.variant.sku if item.variant else None,
                product_name=item.variant.product.name if item.variant and item.variant.product else None,
                size=item.variant.size if item.variant else None,
                color=item.variant.color if item.variant else None,
            )
        )
    return SaleReturnRead(
        id=ret.id,
        return_number=ret.return_number,
        sale_id=ret.sale_id,
        customer_id=ret.customer_id,
        customer_name=ret.customer.name if ret.customer else None,
        sale_number=ret.sale.sale_number if ret.sale else None,
        return_date=ret.return_date,
        reason=ret.reason,
        total_refund_amount=ret.total_refund_amount,
        refund_method=ret.refund_method,
        notes=ret.notes,
        created_by_id=ret.created_by_id,
        created_at=ret.created_at,
        items=items,
    )


@router.post("", response_model=SaleReturnRead, status_code=status.HTTP_201_CREATED)
def create_sale_return(
    request: SaleReturnCreate,
    db: DbSession,
    current_user: Annotated[CurrentUser, Depends(ReturnWriteRoles)],
) -> SaleReturnRead:
    ret = return_service.create_sale_return(db, request, current_user.id)
    return _serialize_return(ret)


@router.get("", response_model=SaleReturnListResponse)
def list_sale_returns(
    db: DbSession,
    current_user: CurrentUser,
    sale_id: int | None = Query(default=None),
    customer_id: int | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> SaleReturnListResponse:
    items, total = return_service.list_sale_returns(db, sale_id, customer_id, search, limit, offset)
    return SaleReturnListResponse(
        items=[_serialize_return(item) for item in items],
        total=total,
    )


@router.get("/{return_id}", response_model=SaleReturnRead)
def get_sale_return(
    return_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> SaleReturnRead:
    ret = return_service.get_sale_return(db, return_id)
    return _serialize_return(ret)
