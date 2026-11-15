from datetime import UTC, datetime, time
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models.invoice import Invoice, InvoiceStatus, PaymentStatus
from app.models.payment import Payment, PaymentMethod
from app.schemas.payments import PaymentCreate, PaymentReversalCreate
from app.services import audit as audit_service

MONEY_QUANTUM = Decimal("0.01")


def _money(value: Decimal) -> Decimal:
    return value.quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


def _payment_datetime(value) -> datetime:
    return datetime.combine(value, time.min).replace(tzinfo=UTC).replace(tzinfo=None)


def _payment_read_matches(payment: Payment, request: PaymentCreate) -> bool:
    return (
        payment.invoice_id > 0
        and not payment.is_reversal
        and _money(payment.amount) == _money(request.amount)
        and payment.payment_method == PaymentMethod(request.payment_method.value)
        and payment.payment_date == _payment_datetime(request.payment_date)
        and payment.reference == request.reference
        and payment.notes == request.notes
    )


def _reversal_read_matches(payment: Payment, request: PaymentReversalCreate, target_id: int) -> bool:
    return (
        payment.is_reversal
        and payment.reversal_of_id == target_id
        and payment.payment_date == _payment_datetime(request.reversal_date)
        and payment.notes == f"Reversal: {request.reason}"
    )


def _load_locked_invoice(db: Session, invoice_id: int) -> Invoice:
    invoice = db.scalar(
        select(Invoice).options(selectinload(Invoice.payments)).where(Invoice.id == invoice_id).with_for_update()
    )
    if invoice is None:
        raise NotFoundError("Invoice not found.")
    return invoice


def _ledger_total(db: Session, invoice_id: int) -> Decimal:
    total = db.scalar(select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.invoice_id == invoice_id))
    return _money(Decimal(total or 0))


def _reconcile_locked_invoice(db: Session, invoice: Invoice) -> Decimal:
    ledger_total = _ledger_total(db, invoice.id)
    stored_total = _money(invoice.amount_paid or Decimal("0.00"))
    if ledger_total != stored_total:
        raise ConflictError("Invoice payment ledger is inconsistent; reconcile it before recording another payment.")
    if ledger_total < Decimal("0.00") or ledger_total > _money(invoice.total_amount):
        raise ConflictError("Invoice payment ledger contains an invalid total.")
    return ledger_total


def _set_invoice_state(invoice: Invoice, amount_paid: Decimal) -> None:
    invoice.amount_paid = amount_paid
    invoice.payment_status = (
        PaymentStatus.PAID
        if amount_paid == _money(invoice.total_amount)
        else PaymentStatus.PARTIALLY_PAID
        if amount_paid > 0
        else PaymentStatus.UNPAID
    )


def _refresh_invoice(db: Session, invoice_id: int) -> Invoice:
    return db.scalar(
        select(Invoice)
        .execution_options(populate_existing=True)
        .options(
            selectinload(Invoice.sale),
            selectinload(Invoice.customer),
            selectinload(Invoice.items),
            selectinload(Invoice.payments),
        )
        .where(Invoice.id == invoice_id)
    )


def list_payments(db: Session, invoice_id: int) -> list[Payment]:
    if db.get(Invoice, invoice_id) is None:
        raise NotFoundError("Invoice not found.")
    return list(
        db.scalars(
            select(Payment).where(Payment.invoice_id == invoice_id).order_by(Payment.payment_date, Payment.id)
        ).all()
    )


def create_payment(db: Session, invoice_id: int, request: PaymentCreate, created_by_id: int) -> tuple[Invoice, bool]:
    invoice = _load_locked_invoice(db, invoice_id)
    if invoice.status != InvoiceStatus.ISSUED:
        raise BusinessRuleError("Voided invoices cannot receive payments.")

    existing = db.scalar(select(Payment).where(Payment.idempotency_key == request.idempotency_key))
    if existing is not None:
        if existing.invoice_id != invoice.id or not _payment_read_matches(existing, request):
            raise ConflictError("The idempotency key is already associated with a different payment request.")
        return _refresh_invoice(db, invoice.id), False

    try:
        amount_paid = _reconcile_locked_invoice(db, invoice)
    except ConflictError:
        existing = db.scalar(select(Payment).where(Payment.idempotency_key == request.idempotency_key))
        if existing is not None and existing.invoice_id == invoice.id and _payment_read_matches(existing, request):
            return _refresh_invoice(db, invoice.id), False
        raise

    amount = _money(request.amount)
    remaining = _money(invoice.total_amount - amount_paid)
    if remaining <= Decimal("0.00"):
        raise BusinessRuleError("This invoice is already fully paid.")
    if amount > remaining:
        raise BusinessRuleError(f"Payment cannot exceed the remaining amount of {remaining:.2f}.")

    new_amount_paid = _money(amount_paid + amount)
    _set_invoice_state(invoice, new_amount_paid)
    payment = Payment(
        invoice_id=invoice.id,
        payment_date=_payment_datetime(request.payment_date),
        amount=amount,
        payment_method=PaymentMethod(request.payment_method.value),
        idempotency_key=request.idempotency_key,
        reference=request.reference,
        notes=request.notes,
        is_reversal=False,
        created_by_id=created_by_id,
        created_at=datetime.now(UTC).replace(tzinfo=None),
    )
    db.add(payment)
    db.flush()
    audit_service.record(
        db,
        actor_user_id=created_by_id,
        action="payment.recorded",
        entity_type="payment",
        entity_id=payment.id,
        details={
            "invoice_id": invoice.id,
            "amount": amount,
            "payment_method": request.payment_method.value,
            "idempotency_key": request.idempotency_key,
        },
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("The idempotency key is already associated with a payment.") from exc
    return _refresh_invoice(db, invoice.id), True


def reverse_payment(
    db: Session, invoice_id: int, payment_id: int, request: PaymentReversalCreate, created_by_id: int
) -> tuple[Invoice, bool]:
    invoice = _load_locked_invoice(db, invoice_id)
    if invoice.status != InvoiceStatus.ISSUED:
        raise BusinessRuleError("Voided invoices cannot have payments reversed.")
    target = next((payment for payment in invoice.payments if payment.id == payment_id), None)
    if target is None or target.is_reversal:
        raise NotFoundError("Payment not found for this invoice.")
    existing = db.scalar(select(Payment).where(Payment.idempotency_key == request.idempotency_key))
    if existing is not None:
        if existing.invoice_id != invoice.id or not _reversal_read_matches(existing, request, target.id):
            raise ConflictError("The idempotency key is already associated with a different payment request.")
        return _refresh_invoice(db, invoice.id), False
    try:
        amount_paid = _reconcile_locked_invoice(db, invoice)
    except ConflictError:
        existing = db.scalar(select(Payment).where(Payment.idempotency_key == request.idempotency_key))
        if (
            existing is not None
            and existing.invoice_id == invoice.id
            and _reversal_read_matches(existing, request, target.id)
        ):
            return _refresh_invoice(db, invoice.id), False
        raise
    if target.reversal is not None:
        raise BusinessRuleError("This payment has already been reversed.")

    new_amount_paid = _money(amount_paid - target.amount)
    if new_amount_paid < Decimal("0.00"):
        raise BusinessRuleError("Reversing this payment would make the invoice payment total negative.")
    _set_invoice_state(invoice, new_amount_paid)
    reversal = Payment(
        invoice_id=invoice.id,
        payment_date=_payment_datetime(request.reversal_date),
        amount=-_money(target.amount),
        payment_method=target.payment_method,
        idempotency_key=request.idempotency_key,
        reference=f"REVERSAL-{target.id}",
        notes=f"Reversal: {request.reason}",
        is_reversal=True,
        reversal_of_id=target.id,
        created_by_id=created_by_id,
        created_at=datetime.now(UTC).replace(tzinfo=None),
    )
    db.add(reversal)
    db.flush()
    audit_service.record(
        db,
        actor_user_id=created_by_id,
        action="payment.reversed",
        entity_type="payment",
        entity_id=target.id,
        details={
            "reversal_id": reversal.id,
            "invoice_id": invoice.id,
            "reversal_amount": target.amount,
            "reason": request.reason,
            "idempotency_key": request.idempotency_key,
        },
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("The idempotency key is already associated with a payment.") from exc
    return _refresh_invoice(db, invoice.id), True
