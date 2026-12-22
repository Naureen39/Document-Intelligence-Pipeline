from __future__ import annotations

import re

from shared.schemas import InvoiceExtraction


INVOICE_NUMBER_RE = re.compile(r"(?:invoice|inv)[\s#:-]*([A-Z0-9-]+)", re.IGNORECASE)
DATE_RE = re.compile(r"(20\d{2}-\d{2}-\d{2})")
TOTAL_RE = re.compile(r"(?:total|amount due)[^\d]*([0-9]+(?:\.[0-9]{1,2})?)", re.IGNORECASE)
DUE_RE = re.compile(r"(?:due|due date)[^\d]*(20\d{2}-\d{2}-\d{2})", re.IGNORECASE)
TAX_RE = re.compile(r"(?:tax)[^\d]*([0-9]+(?:\.[0-9]{1,2})?)", re.IGNORECASE)
CURRENCY_RE = re.compile(r"\b(USD|EUR|GBP|INR|AED|JPY|CAD|AUD)\b", re.IGNORECASE)
VENDOR_RE = re.compile(
    r"(?:from|vendor|seller)\s*[:\-]?\s*([A-Za-z0-9 .,&'-]{3,60}?)"
    r"(?=\s+(?:invoice|inv|date|due|currency|total|tax|amount)\b|\s*$)",
    re.IGNORECASE | re.MULTILINE,
)

PO_RE = re.compile(
    r"\b(?:PO|P\.O\.|purchase order)\b(?:\s*(?:number|no\.?|#))?[\s#:.-]*((?=[A-Z0-9-]*\d)[A-Z0-9][A-Z0-9-]{2,})",
    re.IGNORECASE,
)
TERMS_RE = re.compile(r"payment terms?\s*[:\-]?\s*([A-Za-z0-9 ]{3,30}?)\s*$", re.IGNORECASE | re.MULTILINE)


def _extract(pattern: re.Pattern, text: str) -> str | None:
    m = pattern.search(text)
    if not m:
        return None
    return m.group(1).strip()


def extract_invoice(text: str) -> InvoiceExtraction:
    invoice_number = _extract(INVOICE_NUMBER_RE, text) or "UNKNOWN"
    invoice_date = _extract(DATE_RE, text) or "1970-01-01"
    vendor_name = _extract(VENDOR_RE, text) or "UNKNOWN_VENDOR"
    currency = (_extract(CURRENCY_RE, text) or "USD").upper()

    total_amount_raw = _extract(TOTAL_RE, text)
    total_amount = float(total_amount_raw) if total_amount_raw else 0.0

    due_date = _extract(DUE_RE, text)
    tax_amount_raw = _extract(TAX_RE, text)
    tax_amount = float(tax_amount_raw) if tax_amount_raw else None

    extraction = InvoiceExtraction(
        document_type="invoice",
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        vendor_name=vendor_name,
        currency=currency,
        total_amount=total_amount,
        due_date=due_date,
        tax_amount=tax_amount,
        po_number=_extract(PO_RE, text),
        payment_terms=_extract(TERMS_RE, text),
        confidence_score=0.7,
    )
    return extraction


def make_summary(extraction: InvoiceExtraction) -> str:
    return (
        f"Invoice {extraction.invoice_number} from {extraction.vendor_name} "
        f"dated {extraction.invoice_date} with total {extraction.currency} {extraction.total_amount:.2f}."
    )
