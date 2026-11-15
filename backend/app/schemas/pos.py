from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.payment import PaymentMethod
from app.schemas.invoices import InvoiceRead
from app.schemas.sales import SaleRead


class POSCartItem(BaseModel):
    variant_id: int
    quantity: int = Field(gt=0)
    unit_price: Decimal = Field(gt=Decimal("0.00"), decimal_places=2)
    discount_amount: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"), decimal_places=2)


class POSCheckoutRequest(BaseModel):
    customer_id: int
    items: list[POSCartItem] = Field(min_length=1)
    notes: str | None = None
    payment_method: PaymentMethod = PaymentMethod.CASH
    cash_tendered: Decimal | None = Field(default=None, ge=Decimal("0.00"), decimal_places=2)
    idempotency_key: str | None = None


class POSReceiptItem(BaseModel):
    product_name: str
    size: str
    color: str
    sku: str
    quantity: int
    unit_price: Decimal
    discount_amount: Decimal
    total_amount: Decimal


class POSReceiptData(BaseModel):
    boutique_name: str
    boutique_phone: str | None
    boutique_address: str | None
    currency: str
    sale_number: str
    invoice_number: str
    date_str: str
    customer_name: str
    cashier_name: str
    items: list[POSReceiptItem]
    subtotal: Decimal
    discount_total: Decimal
    total_amount: Decimal
    amount_paid: Decimal
    change_due: Decimal
    payment_method: str
    return_policy_note: str


class POSCheckoutResponse(BaseModel):
    sale: SaleRead
    invoice: InvoiceRead
    receipt: POSReceiptData
