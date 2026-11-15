from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.models.customer import Customer
from app.schemas.customer import CustomerCreate, CustomerUpdate


def _customer_or_404(db: Session, customer_id: int) -> Customer:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise NotFoundError("Customer not found.")
    return customer


def list_customers(
    db: Session, search: str | None, include_inactive: bool, limit: int, offset: int
) -> tuple[list[Customer], int]:
    statement = select(Customer).order_by(Customer.is_walk_in.desc(), Customer.name, Customer.id)
    count_statement = select(func.count(Customer.id))
    filters = []
    if not include_inactive:
        filters.append(Customer.is_active.is_(True))
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(or_(Customer.name.ilike(pattern), Customer.phone.ilike(pattern), Customer.email.ilike(pattern)))
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
    total = int(db.scalar(count_statement) or 0)
    return list(db.scalars(statement.offset(offset).limit(limit)).all()), total


def create_customer(db: Session, request: CustomerCreate, created_by_id: int) -> Customer:
    customer = Customer(**request.model_dump(), created_by_id=created_by_id, is_walk_in=False)
    customer.name = request.name.strip()
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer


def update_customer(db: Session, customer_id: int, request: CustomerUpdate) -> Customer:
    customer = _customer_or_404(db, customer_id)
    if customer.is_walk_in and (not request.is_active or request.name.strip() != customer.name):
        raise BusinessRuleError("The walk-in customer cannot be deactivated or renamed.")
    for field, value in request.model_dump().items():
        setattr(customer, field, value)
    customer.name = request.name.strip()
    db.commit()
    db.refresh(customer)
    return customer


def get_customer(db: Session, customer_id: int) -> Customer:
    return _customer_or_404(db, customer_id)


def get_walk_in_customer(db: Session) -> Customer:
    customer = db.scalar(select(Customer).where(Customer.is_walk_in.is_(True), Customer.is_active.is_(True)))
    if customer is None:
        raise NotFoundError("Walk-in customer is not configured.")
    return customer


def customer_detail_read(customer: Customer) -> dict:
    return {
        "id": customer.id,
        "name": customer.name,
        "phone": customer.phone,
        "email": customer.email,
        "address": customer.address,
        "notes": customer.notes,
        "is_walk_in": customer.is_walk_in,
        "is_active": customer.is_active,
        "created_by_id": customer.created_by_id,
        "created_at": customer.created_at,
        "updated_at": customer.updated_at,
        "history": {"sales": [], "invoices": [], "purchases": []},
    }
