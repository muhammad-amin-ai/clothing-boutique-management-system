from datetime import UTC, datetime, time
from decimal import Decimal
from io import BytesIO

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models.business_profile import BusinessProfile
from app.models.catalog import ProductVariant
from app.models.customer import Customer
from app.models.invoice import Invoice, InvoiceItem, InvoiceStatus, PaymentStatus
from app.models.sale import Sale, SaleItem, SaleStatus
from app.schemas.invoices import InvoiceCreate
from app.services import audit as audit_service


def _invoice_query():
    return select(Invoice).options(
        selectinload(Invoice.sale),
        selectinload(Invoice.customer),
        selectinload(Invoice.items),
        selectinload(Invoice.payments),
    )


def get_invoice(db: Session, invoice_id: int) -> Invoice:
    invoice = db.scalar(_invoice_query().where(Invoice.id == invoice_id))
    if invoice is None:
        raise NotFoundError("Invoice not found.")
    return invoice


def list_invoices(
    db: Session, customer_id: int | None, search: str | None, limit: int, offset: int
) -> tuple[list[Invoice], int]:
    statement = (
        _invoice_query()
        .join(Invoice.customer)
        .join(Invoice.sale)
        .order_by(Invoice.invoice_date.desc(), Invoice.id.desc())
    )
    count_statement = select(func.count(Invoice.id)).join(Invoice.customer).join(Invoice.sale)
    filters = [Invoice.status == InvoiceStatus.ISSUED]
    if customer_id is not None:
        filters.append(Invoice.customer_id == customer_id)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(Invoice.invoice_number.ilike(pattern), Sale.sale_number.ilike(pattern), Customer.name.ilike(pattern))
        )
    total = int(db.scalar(count_statement.where(*filters)) or 0)
    return list(db.scalars(statement.where(*filters).offset(offset).limit(limit)).unique().all()), total


def create_invoice(db: Session, request: InvoiceCreate, created_by_id: int) -> Invoice:
    sale = db.scalar(
        select(Sale)
        .options(
            selectinload(Sale.customer),
            selectinload(Sale.items).selectinload(SaleItem.variant).selectinload(ProductVariant.product),
        )
        .where(Sale.id == request.sale_id)
        .with_for_update()
    )
    if sale is None:
        raise NotFoundError("Sale not found.")
    if sale.status != SaleStatus.POSTED:
        raise BusinessRuleError("Only posted sales can be invoiced.")
    if db.scalar(select(Invoice.id).where(Invoice.sale_id == sale.id)) is not None:
        raise ConflictError("This sale already has an invoice.")
    invoice_number = request.invoice_number.strip().upper()
    if db.scalar(select(Invoice.id).where(Invoice.invoice_number == invoice_number)) is not None:
        raise ConflictError("Invoice number already exists.")

    invoice = Invoice(
        sale_id=sale.id,
        customer_id=sale.customer_id,
        invoice_number=invoice_number,
        invoice_date=datetime.combine(request.invoice_date, time.min).replace(tzinfo=UTC).replace(tzinfo=None),
        status=InvoiceStatus.ISSUED,
        payment_status=PaymentStatus.UNPAID,
        amount_paid=Decimal("0.00"),
        subtotal=sale.subtotal,
        discount_total=sale.discount_total,
        total_amount=sale.total_amount,
        notes=request.notes,
        created_by_id=created_by_id,
    )
    db.add(invoice)
    db.flush()
    for sale_item in sale.items:
        db.add(
            InvoiceItem(
                invoice_id=invoice.id,
                sale_item_id=sale_item.id,
                variant_id=sale_item.variant_id,
                product_name=sale_item.variant.product.name,
                sku=sale_item.variant.sku,
                size=sale_item.variant.size,
                color=sale_item.variant.color,
                quantity=sale_item.quantity,
                unit_price=sale_item.unit_price,
                discount_amount=sale_item.discount_amount,
                line_subtotal=sale_item.line_subtotal,
                line_total=sale_item.line_total,
            )
        )
    audit_service.record(
        db,
        actor_user_id=created_by_id,
        action="invoice.issued",
        entity_type="invoice",
        entity_id=invoice.id,
        details={
            "invoice_number": invoice.invoice_number,
            "sale_id": invoice.sale_id,
            "total_amount": invoice.total_amount,
        },
    )
    db.commit()
    return get_invoice(db, invoice.id)


def invoice_read(invoice: Invoice) -> dict:
    amount_paid = invoice.amount_paid or Decimal("0.00")
    remaining_amount = max(invoice.total_amount - amount_paid, Decimal("0.00"))
    return {
        "id": invoice.id,
        "sale_id": invoice.sale_id,
        "sale_number": invoice.sale.sale_number,
        "customer_id": invoice.customer_id,
        "customer_name": invoice.customer.name,
        "customer_is_walk_in": invoice.customer.is_walk_in,
        "invoice_number": invoice.invoice_number,
        "invoice_date": invoice.invoice_date,
        "status": invoice.status.value,
        "payment_status": invoice.payment_status.value,
        "subtotal": invoice.subtotal,
        "discount_total": invoice.discount_total,
        "total_amount": invoice.total_amount,
        "amount_paid": amount_paid,
        "remaining_amount": remaining_amount,
        "notes": invoice.notes,
        "created_by_id": invoice.created_by_id,
        "created_at": invoice.created_at,
        "updated_at": invoice.updated_at,
        "items": [
            {
                "id": item.id,
                "sale_item_id": item.sale_item_id,
                "variant_id": item.variant_id,
                "product_name": item.product_name,
                "sku": item.sku,
                "size": item.size,
                "color": item.color,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "discount_amount": item.discount_amount,
                "line_subtotal": item.line_subtotal,
                "line_total": item.line_total,
            }
            for item in invoice.items
        ],
        "payments": [
            {
                "id": payment.id,
                "invoice_id": payment.invoice_id,
                "payment_date": payment.payment_date,
                "amount": payment.amount,
                "payment_method": payment.payment_method.value,
                "idempotency_key": payment.idempotency_key,
                "reference": payment.reference,
                "notes": payment.notes,
                "is_reversal": payment.is_reversal,
                "reversal_of_id": payment.reversal_of_id,
                "created_by_id": payment.created_by_id,
                "created_at": payment.created_at,
            }
            for payment in invoice.payments
        ],
    }


def get_invoice_for_sale(db: Session, sale_id: int) -> Invoice:
    invoice = db.scalar(_invoice_query().where(Invoice.sale_id == sale_id))
    if invoice is None:
        raise NotFoundError("Invoice not found for this sale.")
    return invoice


def render_invoice_pdf(db: Session, invoice: Invoice) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    profile = db.get(BusinessProfile, 1)
    currency = profile.currency if profile else "PKR"
    business_name = profile.business_name if profile else "Clothing Boutique"
    business_contact = (
        " · ".join(value for value in (profile.phone, profile.email, profile.address) if value) if profile else ""
    )
    amount_paid = invoice.amount_paid or Decimal("0.00")
    remaining_amount = max(invoice.total_amount - amount_paid, Decimal("0.00"))
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=16 * mm, leftMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph(business_name, styles["Title"]),
        Paragraph(profile.business_type if profile else "Boutique", styles["Normal"]),
    ]
    if business_contact:
        story.append(Paragraph(business_contact, styles["Normal"]))
    invoice_context = (
        f"Date: {invoice.invoice_date:%d %b %Y}<br/>"
        f"Customer: {invoice.customer.name}<br/>"
        f"Sale: {invoice.sale.sale_number}"
    )
    story.extend(
        [
            Spacer(1, 8 * mm),
            Paragraph(f"<b>INVOICE</b> &nbsp; {invoice.invoice_number}", styles["Heading2"]),
            Paragraph(invoice_context, styles["Normal"]),
            Spacer(1, 6 * mm),
        ]
    )
    rows = [["Item / Variant", "Qty", "Unit price", "Discount", "Total"]]
    for item in invoice.items:
        rows.append(
            [
                f"{item.product_name} · {item.color}/{item.size} · {item.sku}",
                str(item.quantity),
                f"{currency} {item.unit_price:.2f}",
                f"{currency} {item.discount_amount:.2f}",
                f"{currency} {item.line_total:.2f}",
            ]
        )
    table = Table(rows, colWidths=[82 * mm, 15 * mm, 27 * mm, 27 * mm, 27 * mm], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24324a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
                ("TOPPADDING", (0, 0), (-1, 0), 7),
            ]
        )
    )
    story.append(table)
    totals = (
        f"Subtotal: <b>{currency} {invoice.subtotal:.2f}</b><br/>"
        f"Discount: <b>{currency} {invoice.discount_total:.2f}</b><br/>"
        f"Paid: <b>{currency} {amount_paid:.2f}</b><br/>"
        f"Remaining: <b>{currency} {remaining_amount:.2f}</b><br/>"
        f"<font size=13>Total: <b>{currency} {invoice.total_amount:.2f}</b></font>"
    )
    story.extend(
        [
            Spacer(1, 6 * mm),
            Paragraph(totals, styles["Normal"]),
        ]
    )
    if invoice.notes:
        story.extend([Spacer(1, 5 * mm), Paragraph(f"Notes: {invoice.notes}", styles["Normal"])])
    document.build(story)
    return buffer.getvalue()
