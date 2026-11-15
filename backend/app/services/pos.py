import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.business_profile import BusinessProfile
from app.models.customer import Customer
from app.models.invoice import Invoice
from app.models.sale import Sale
from app.models.user import User
from app.schemas.invoices import InvoiceCreate, InvoiceRead
from app.schemas.payments import PaymentCreate
from app.schemas.pos import (
    POSCheckoutRequest,
    POSCheckoutResponse,
    POSReceiptData,
    POSReceiptItem,
)
from app.schemas.sales import SaleCreate, SaleItemCreate, SaleRead
from app.services.invoices import create_invoice, get_invoice, invoice_read
from app.services.payments import create_payment
from app.services.sales import create_sale, get_sale, sale_read


def _generate_pos_sale_number(db: Session) -> str:
    today_prefix = f"POS-{datetime.now(UTC).strftime('%Y%m%d')}"
    last_sale = db.scalar(
        select(Sale.sale_number).where(Sale.sale_number.like(f"{today_prefix}-%")).order_by(Sale.id.desc()).limit(1)
    )
    if not last_sale:
        return f"{today_prefix}-0001"
    try:
        suffix = int(last_sale.split("-")[-1])
        return f"{today_prefix}-{suffix + 1:04d}"
    except (ValueError, IndexError):
        return f"{today_prefix}-{uuid.uuid4().hex[:4].upper()}"


def _generate_pos_invoice_number(db: Session) -> str:
    today_prefix = f"INV-{datetime.now(UTC).strftime('%Y%m%d')}"
    last_inv = db.scalar(
        select(Invoice.invoice_number)
        .where(Invoice.invoice_number.like(f"{today_prefix}-%"))
        .order_by(Invoice.id.desc())
        .limit(1)
    )
    if not last_inv:
        return f"{today_prefix}-0001"
    try:
        suffix = int(last_inv.split("-")[-1])
        return f"{today_prefix}-{suffix + 1:04d}"
    except (ValueError, IndexError):
        return f"{today_prefix}-{uuid.uuid4().hex[:4].upper()}"


def pos_checkout(db: Session, request: POSCheckoutRequest, user_id: int) -> POSCheckoutResponse:
    today = datetime.now(UTC).date()
    sale_number = _generate_pos_sale_number(db)
    invoice_number = _generate_pos_invoice_number(db)

    # 1. Create Sale
    sale_create = SaleCreate(
        customer_id=request.customer_id,
        sale_number=sale_number,
        sale_date=today,
        notes=request.notes or "POS Counter Sale",
        items=[
            SaleItemCreate(
                variant_id=item.variant_id,
                quantity=item.quantity,
                unit_price=item.unit_price,
                discount_amount=item.discount_amount,
            )
            for item in request.items
        ],
    )
    sale = create_sale(db, sale_create, user_id)

    # 2. Automatically create Invoice for this Sale
    invoice_create = InvoiceCreate(
        sale_id=sale.id,
        invoice_number=invoice_number,
        invoice_date=today,
        notes=f"POS Invoice for {sale.sale_number}",
    )
    invoice = create_invoice(db, invoice_create, user_id)

    # 3. Process payment
    amount_paid = Decimal("0.00")
    if request.payment_method:
        target_payment = sale.total_amount
        idempotency_key = request.idempotency_key or f"pos-{sale.id}-{uuid.uuid4().hex[:12]}"
        payment_create = PaymentCreate(
            payment_date=today,
            amount=target_payment,
            payment_method=request.payment_method,
            idempotency_key=idempotency_key,
            reference=f"POS-{sale.sale_number}",
            notes="POS Cashier Checkout",
        )
        updated_inv, _ = create_payment(db, invoice.id, payment_create, user_id)
        amount_paid = updated_inv.amount_paid

    # Reload fresh invoice and sale with relations
    refreshed_invoice = get_invoice(db, invoice.id)
    refreshed_sale = get_sale(db, sale.id)

    # 4. Assemble POS Thermal Receipt Data
    profile = db.scalar(select(BusinessProfile).limit(1))
    cashier = db.get(User, user_id)
    customer = db.get(Customer, request.customer_id)

    boutique_name = profile.business_name if profile else "Clothing Boutique"
    boutique_phone = profile.phone if profile else ""
    boutique_address = profile.address if profile else ""
    currency = profile.currency if profile else "PKR"

    cash_tendered = request.cash_tendered or amount_paid
    change_due = max(Decimal("0.00"), cash_tendered - sale.total_amount)

    receipt_items = []
    for s_item in refreshed_sale.items:
        receipt_items.append(
            POSReceiptItem(
                product_name=s_item.variant.product.name,
                size=s_item.variant.size,
                color=s_item.variant.color,
                sku=s_item.variant.sku,
                quantity=s_item.quantity,
                unit_price=s_item.unit_price,
                discount_amount=s_item.discount_amount,
                total_amount=s_item.line_total,
            )
        )

    receipt = POSReceiptData(
        boutique_name=boutique_name,
        boutique_phone=boutique_phone,
        boutique_address=boutique_address,
        currency=currency,
        sale_number=sale.sale_number,
        invoice_number=refreshed_invoice.invoice_number,
        date_str=datetime.now(UTC).strftime("%d-%b-%Y %I:%M %p"),
        customer_name=customer.name if customer else "Walk-in Customer",
        cashier_name=cashier.full_name if cashier else "Cashier",
        items=receipt_items,
        subtotal=sale.subtotal,
        discount_total=sale.discount_total,
        total_amount=sale.total_amount,
        amount_paid=amount_paid,
        change_due=change_due,
        payment_method=request.payment_method.value.upper(),
        return_policy_note="Exchange within 7 days with original receipt. No cash refunds on altered items.",
    )

    return POSCheckoutResponse(
        sale=SaleRead.model_validate(sale_read(refreshed_sale)),
        invoice=InvoiceRead.model_validate(invoice_read(refreshed_invoice)),
        receipt=receipt,
    )
