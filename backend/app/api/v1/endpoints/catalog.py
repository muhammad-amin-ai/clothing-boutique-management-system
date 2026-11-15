from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import CurrentUser, DbSession, require_roles
from app.models.catalog import Category, Department, Product, ProductVariant
from app.models.user import User, UserRole
from app.schemas.catalog import (
    CategoryCreate,
    CategoryRead,
    CategoryUpdate,
    DepartmentCreate,
    DepartmentRead,
    DepartmentUpdate,
    ProductCreate,
    ProductListResponse,
    ProductRead,
    ProductUpdate,
    ProductVariantCreate,
    ProductVariantRead,
    ProductVariantUpdate,
)
from app.services import catalog as catalog_service

router = APIRouter(tags=["Catalog"])
CatalogManager = Annotated[User, Depends(require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))]


def _category_read(category: Category) -> CategoryRead:
    return CategoryRead(
        id=category.id,
        department_id=category.department_id,
        department_code=str(category.department.code),
        department_name=category.department.name,
        name=category.name,
        is_active=category.is_active,
        created_at=category.created_at,
        updated_at=category.updated_at,
    )


def _product_read(product: Product) -> ProductRead:
    return ProductRead(
        id=product.id,
        category_id=product.category_id,
        category_name=product.category.name,
        department_id=product.category.department.id,
        department_code=str(product.category.department.code),
        department_name=product.category.department.name,
        name=product.name,
        description=product.description,
        is_active=product.is_active,
        variants=[ProductVariantRead.model_validate(variant) for variant in product.variants],
        created_at=product.created_at,
        updated_at=product.updated_at,
    )


@router.get("/departments", response_model=list[DepartmentRead])
def list_departments(
    db: DbSession,
    _: CurrentUser,
    include_inactive: bool = False,
) -> list[Department]:
    return list(catalog_service.list_departments(db, include_inactive))


@router.post("/departments", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
def create_department(request: DepartmentCreate, db: DbSession, _: CatalogManager) -> Department:
    return catalog_service.create_department(db, request)


@router.put("/departments/{department_id}", response_model=DepartmentRead)
def update_department(department_id: int, request: DepartmentUpdate, db: DbSession, _: CatalogManager) -> Department:
    return catalog_service.update_department(db, department_id, request)


@router.get("/categories", response_model=list[CategoryRead])
def list_categories(
    db: DbSession,
    _: CurrentUser,
    department_id: int | None = Query(default=None, gt=0),
    search: str | None = Query(default=None, max_length=100),
    include_inactive: bool = False,
) -> list[CategoryRead]:
    return [
        _category_read(category)
        for category in catalog_service.list_categories(db, department_id, search, include_inactive)
    ]


@router.post("/categories", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(request: CategoryCreate, db: DbSession, _: CatalogManager) -> CategoryRead:
    return _category_read(catalog_service.create_category(db, request))


@router.put("/categories/{category_id}", response_model=CategoryRead)
def update_category(category_id: int, request: CategoryUpdate, db: DbSession, _: CatalogManager) -> CategoryRead:
    return _category_read(catalog_service.update_category(db, category_id, request))


@router.get("/products", response_model=ProductListResponse)
def list_products(
    db: DbSession,
    _: CurrentUser,
    search: str | None = Query(default=None, max_length=100),
    department: str | None = Query(default=None, pattern="^(women|men)$"),
    category_id: int | None = Query(default=None, gt=0),
    is_active: bool | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ProductListResponse:
    products, total = catalog_service.list_products(db, search, department, category_id, is_active, limit, offset)
    return ProductListResponse(
        items=[_product_read(product) for product in products], total=total, limit=limit, offset=offset
    )


@router.post("/products", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(request: ProductCreate, db: DbSession, current_user: CatalogManager) -> ProductRead:
    return _product_read(catalog_service.create_product(db, request, current_user.id))


@router.put("/products/{product_id}", response_model=ProductRead)
def update_product(product_id: int, request: ProductUpdate, db: DbSession, current_user: CatalogManager) -> ProductRead:
    return _product_read(catalog_service.update_product(db, product_id, request, current_user.id))


@router.delete("/products/{product_id}", response_model=ProductRead)
def deactivate_product(product_id: int, db: DbSession, current_user: CatalogManager) -> ProductRead:
    return _product_read(catalog_service.deactivate_product(db, product_id, current_user.id))


@router.get("/products/{product_id}/variants", response_model=list[ProductVariantRead])
def list_variants(
    product_id: int, db: DbSession, _: CurrentUser, include_inactive: bool = False
) -> list[ProductVariant]:
    return list(catalog_service.list_variants(db, product_id, include_inactive))


@router.post("/products/{product_id}/variants", response_model=ProductVariantRead, status_code=status.HTTP_201_CREATED)
def create_variant(
    product_id: int, request: ProductVariantCreate, db: DbSession, current_user: CatalogManager
) -> ProductVariant:
    return catalog_service.create_variant(db, product_id, request, current_user.id)


@router.put("/products/{product_id}/variants/{variant_id}", response_model=ProductVariantRead)
def update_variant(
    product_id: int, variant_id: int, request: ProductVariantUpdate, db: DbSession, current_user: CatalogManager
) -> ProductVariant:
    return catalog_service.update_variant(db, product_id, variant_id, request, current_user.id)


@router.delete("/products/{product_id}/variants/{variant_id}", response_model=ProductVariantRead)
def deactivate_variant(product_id: int, variant_id: int, db: DbSession, current_user: CatalogManager) -> ProductVariant:
    return catalog_service.deactivate_variant(db, product_id, variant_id, current_user.id)
