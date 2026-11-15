from collections.abc import Sequence

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.catalog import (
    Category,
    Department,
    DepartmentCode,
    Product,
    ProductVariant,
)
from app.schemas.catalog import (
    CategoryCreate,
    CategoryUpdate,
    DepartmentCreate,
    DepartmentUpdate,
    ProductCreate,
    ProductUpdate,
    ProductVariantCreate,
    ProductVariantUpdate,
)
from app.services import audit as audit_service


def _get_department(db: Session, department_id: int) -> Department:
    department = db.get(Department, department_id)
    if department is None:
        raise NotFoundError("Department not found.")
    return department


def list_departments(db: Session, include_inactive: bool) -> Sequence[Department]:
    statement = select(Department).order_by(Department.name)
    if not include_inactive:
        statement = statement.where(Department.is_active.is_(True))
    return db.scalars(statement).all()


def create_department(db: Session, request: DepartmentCreate) -> Department:
    try:
        DepartmentCode(request.code)
    except ValueError as exc:
        raise ConflictError("Department code must be women or men.") from exc
    if db.scalar(select(Department).where(Department.code == request.code)):
        raise ConflictError("Department code already exists.")
    department = Department(**request.model_dump())
    db.add(department)
    db.commit()
    db.refresh(department)
    return department


def update_department(db: Session, department_id: int, request: DepartmentUpdate) -> Department:
    department = _get_department(db, department_id)
    department.name = request.name
    department.is_active = request.is_active
    db.commit()
    db.refresh(department)
    return department


def list_categories(
    db: Session, department_id: int | None, search: str | None, include_inactive: bool
) -> Sequence[Category]:
    statement = (
        select(Category).options(selectinload(Category.department)).join(Category.department).order_by(Category.name)
    )
    if department_id is not None:
        statement = statement.where(Category.department_id == department_id)
    if search:
        statement = statement.where(Category.name.ilike(f"%{search.strip()}%"))
    if not include_inactive:
        statement = statement.where(Category.is_active.is_(True))
    return db.scalars(statement).all()


def create_category(db: Session, request: CategoryCreate) -> Category:
    department = _get_department(db, request.department_id)
    if not department.is_active:
        raise ConflictError("Cannot add a category to an inactive department.")
    duplicate = db.scalar(
        select(Category).where(
            Category.department_id == request.department_id, func.lower(Category.name) == request.name.lower()
        )
    )
    if duplicate:
        raise ConflictError("Category already exists in this department.")
    category = Category(**request.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def update_category(db: Session, category_id: int, request: CategoryUpdate) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise NotFoundError("Category not found.")
    _get_department(db, request.department_id)
    duplicate = db.scalar(
        select(Category).where(
            Category.id != category_id,
            Category.department_id == request.department_id,
            func.lower(Category.name) == request.name.lower(),
        )
    )
    if duplicate:
        raise ConflictError("Category already exists in this department.")
    category.department_id = request.department_id
    category.name = request.name
    category.is_active = request.is_active
    db.commit()
    db.refresh(category)
    return category


def _get_product(db: Session, product_id: int) -> Product:
    product = db.scalar(
        select(Product)
        .where(Product.id == product_id)
        .options(selectinload(Product.category).selectinload(Category.department), selectinload(Product.variants))
    )
    if product is None:
        raise NotFoundError("Product not found.")
    return product


def list_products(
    db: Session,
    search: str | None,
    department_code: str | None,
    category_id: int | None,
    is_active: bool | None,
    limit: int,
    offset: int,
) -> tuple[Sequence[Product], int]:
    statement = (
        select(Product)
        .join(Product.category)
        .join(Category.department)
        .options(selectinload(Product.category).selectinload(Category.department), selectinload(Product.variants))
        .order_by(Product.name, Product.id)
    )
    count_statement = select(func.count(Product.id)).join(Product.category).join(Category.department)
    filters = []
    if search:
        term = f"%{search.strip()}%"
        filters.append(or_(Product.name.ilike(term), Product.description.ilike(term)))
    if department_code:
        filters.append(Department.code == department_code.strip().lower())
    if category_id is not None:
        filters.append(Product.category_id == category_id)
    if is_active is not None:
        filters.append(Product.is_active.is_(is_active))
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
    total = db.scalar(count_statement) or 0
    return db.scalars(statement.offset(offset).limit(limit)).all(), total


def create_product(db: Session, request: ProductCreate, actor_user_id: int) -> Product:
    category = db.scalar(
        select(Category).options(selectinload(Category.department)).where(Category.id == request.category_id)
    )
    if category is None:
        raise NotFoundError("Category not found.")
    if not category.is_active or not category.department.is_active:
        raise ConflictError("Products require an active category and department.")
    product = Product(**request.model_dump())
    db.add(product)
    db.flush()
    audit_service.record(
        db,
        actor_user_id=actor_user_id,
        action="product.created",
        entity_type="product",
        entity_id=product.id,
        details=request.model_dump(),
    )
    db.commit()
    return _get_product(db, product.id)


def update_product(db: Session, product_id: int, request: ProductUpdate, actor_user_id: int) -> Product:
    product = _get_product(db, product_id)
    category = db.scalar(
        select(Category).options(selectinload(Category.department)).where(Category.id == request.category_id)
    )
    if category is None:
        raise NotFoundError("Category not found.")
    if not category.is_active or not category.department.is_active:
        raise ConflictError("Products require an active category and department.")
    before = {field: getattr(product, field) for field in request.model_dump()}
    for field, value in request.model_dump().items():
        setattr(product, field, value)
    audit_service.record(
        db,
        actor_user_id=actor_user_id,
        action="product.updated",
        entity_type="product",
        entity_id=product.id,
        details={"before": before, "after": request.model_dump()},
    )
    db.commit()
    return _get_product(db, product_id)


def deactivate_product(db: Session, product_id: int, actor_user_id: int) -> Product:
    product = _get_product(db, product_id)
    product.is_active = False
    audit_service.record(
        db,
        actor_user_id=actor_user_id,
        action="product.deleted",
        entity_type="product",
        entity_id=product.id,
        details={"is_active": False},
    )
    db.commit()
    return _get_product(db, product_id)


def list_variants(db: Session, product_id: int, include_inactive: bool) -> Sequence[ProductVariant]:
    if db.scalar(select(Product.id).where(Product.id == product_id)) is None:
        raise NotFoundError("Product not found.")
    statement = (
        select(ProductVariant)
        .where(ProductVariant.product_id == product_id)
        .order_by(ProductVariant.color, ProductVariant.size, ProductVariant.id)
    )
    if not include_inactive:
        statement = statement.where(ProductVariant.is_active.is_(True))
    return db.scalars(statement).all()


def _ensure_variant_uniqueness(
    db: Session, request: ProductVariantCreate | ProductVariantUpdate, variant_id: int | None = None
) -> None:
    sku_statement = select(ProductVariant).where(ProductVariant.sku == request.sku)
    if variant_id is not None:
        sku_statement = sku_statement.where(ProductVariant.id != variant_id)
    if db.scalar(sku_statement):
        raise ConflictError("SKU already exists.")
    if request.barcode:
        barcode_statement = select(ProductVariant).where(ProductVariant.barcode == request.barcode)
        if variant_id is not None:
            barcode_statement = barcode_statement.where(ProductVariant.id != variant_id)
        if db.scalar(barcode_statement):
            raise ConflictError("Barcode already exists.")


def create_variant(db: Session, product_id: int, request: ProductVariantCreate, actor_user_id: int) -> ProductVariant:
    product = _get_product(db, product_id)
    if not product.is_active:
        raise ConflictError("Cannot add a variant to an inactive product.")
    _ensure_variant_uniqueness(db, request)
    variant = ProductVariant(product_id=product_id, **request.model_dump())
    db.add(variant)
    db.flush()
    audit_service.record(
        db,
        actor_user_id=actor_user_id,
        action="product_variant.created",
        entity_type="product_variant",
        entity_id=variant.id,
        details=request.model_dump(),
    )
    db.commit()
    db.refresh(variant)
    return variant


def update_variant(
    db: Session, product_id: int, variant_id: int, request: ProductVariantUpdate, actor_user_id: int
) -> ProductVariant:
    _get_product(db, product_id)
    variant = db.scalar(
        select(ProductVariant).where(ProductVariant.id == variant_id, ProductVariant.product_id == product_id)
    )
    if variant is None:
        raise NotFoundError("Product variant not found.")
    _ensure_variant_uniqueness(db, request, variant_id)
    before = {field: getattr(variant, field) for field in request.model_dump()}
    for field, value in request.model_dump().items():
        setattr(variant, field, value)
    audit_service.record(
        db,
        actor_user_id=actor_user_id,
        action="product_variant.updated",
        entity_type="product_variant",
        entity_id=variant.id,
        details={"before": before, "after": request.model_dump()},
    )
    db.commit()
    db.refresh(variant)
    return variant


def deactivate_variant(db: Session, product_id: int, variant_id: int, actor_user_id: int) -> ProductVariant:
    _get_product(db, product_id)
    variant = db.scalar(
        select(ProductVariant).where(ProductVariant.id == variant_id, ProductVariant.product_id == product_id)
    )
    if variant is None:
        raise NotFoundError("Product variant not found.")
    variant.is_active = False
    audit_service.record(
        db,
        actor_user_id=actor_user_id,
        action="product_variant.deleted",
        entity_type="product_variant",
        entity_id=variant.id,
        details={"is_active": False},
    )
    db.commit()
    db.refresh(variant)
    return variant
