from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.deps import CurrentUser, DbSession, require_roles
from app.models.user import User, UserRole
from app.schemas.invoices import InvoiceCreate, InvoiceListResponse, InvoiceRead
from app.schemas.payments import PaymentCreate, PaymentRead, PaymentReversalCreate
from app.services import invoices as invoice_service
from app.services import payments as payment_service

router = APIRouter(prefix="/invoices", tags=["Invoices"])
InvoiceManager = Annotated[User, Depends(require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))]


@router.get("", response_model=InvoiceListResponse)
def list_invoices(
    db: DbSession,
    _: CurrentUser,
    customer_id: int | None = Query(default=None, gt=0),
    search: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> InvoiceListResponse:
    invoices, total = invoice_service.list_invoices(db, customer_id, search, limit, offset)
    return InvoiceListResponse(
        items=[InvoiceRead.model_validate(invoice_service.invoice_read(invoice)) for invoice in invoices],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{invoice_id}", response_model=InvoiceRead)
def get_invoice(invoice_id: int, db: DbSession, _: CurrentUser) -> dict:
    return invoice_service.invoice_read(invoice_service.get_invoice(db, invoice_id))


@router.post("", response_model=InvoiceRead, status_code=status.HTTP_201_CREATED)
def create_invoice(request: InvoiceCreate, db: DbSession, current_user: InvoiceManager) -> dict:
    return invoice_service.invoice_read(invoice_service.create_invoice(db, request, current_user.id))


@router.get("/{invoice_id}/payments", response_model=list[PaymentRead])
def list_invoice_payments(invoice_id: int, db: DbSession, _: CurrentUser) -> list[PaymentRead]:
    return [PaymentRead.model_validate(payment) for payment in payment_service.list_payments(db, invoice_id)]


@router.post("/{invoice_id}/payments", response_model=InvoiceRead, status_code=status.HTTP_201_CREATED)
def create_invoice_payment(
    invoice_id: int, request: PaymentCreate, db: DbSession, current_user: InvoiceManager
) -> dict:
    invoice, _created = payment_service.create_payment(db, invoice_id, request, current_user.id)
    return invoice_service.invoice_read(invoice)


@router.post(
    "/{invoice_id}/payments/{payment_id}/reverse", response_model=InvoiceRead, status_code=status.HTTP_201_CREATED
)
def reverse_invoice_payment(
    invoice_id: int, payment_id: int, request: PaymentReversalCreate, db: DbSession, current_user: InvoiceManager
) -> dict:
    invoice, _created = payment_service.reverse_payment(db, invoice_id, payment_id, request, current_user.id)
    return invoice_service.invoice_read(invoice)


@router.get("/{invoice_id}/pdf")
def get_invoice_pdf(invoice_id: int, db: DbSession, _: CurrentUser) -> Response:
    invoice = invoice_service.get_invoice(db, invoice_id)
    pdf = invoice_service.render_invoice_pdf(db, invoice)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{invoice.invoice_number}.pdf"'},
    )
