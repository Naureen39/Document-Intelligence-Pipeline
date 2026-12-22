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


WEIGHTS = {
    "invoice_number": 0.15,
    "invoice_date": 0.15,
    "vendor_name": 0.15,
    "currency": 0.15,
    "total_amount": 0.15,
    "due_date": 0.10,
    "tax_amount": 0.05,
    "po_number": 0.05,
    "payment_terms": 0.05,
}


def extract_invoice(text: str) -> InvoiceExtraction:
    raw = {
        "invoice_number": _extract(INVOICE_NUMBER_RE, text),
        "invoice_date": _extract(DATE_RE, text),
        "vendor_name": _extract(VENDOR_RE, text),
        "currency": _extract(CURRENCY_RE, text),
        "total_amount": _extract(TOTAL_RE, text),
        "due_date": _extract(DUE_RE, text),
        "tax_amount": _extract(TAX_RE, text),
        "po_number": _extract(PO_RE, text),
        "payment_terms": _extract(TERMS_RE, text),
    }
    # Share of the weighted fields that were actually found in the text.
    # It says how complete the extraction is, not whether the values are right.
    confidence = round(sum(w for name, w in WEIGHTS.items() if raw[name] is not None), 2)

    return InvoiceExtraction(
        document_type="invoice",
        invoice_number=raw["invoice_number"] or "UNKNOWN",
        invoice_date=raw["invoice_date"] or "1970-01-01",
        vendor_name=raw["vendor_name"] or "UNKNOWN_VENDOR",
        currency=(raw["currency"] or "USD").upper(),
        total_amount=float(raw["total_amount"]) if raw["total_amount"] else 0.0,
        due_date=raw["due_date"],
        tax_amount=float(raw["tax_amount"]) if raw["tax_amount"] else None,
        po_number=raw["po_number"],
        payment_terms=raw["payment_terms"],
        confidence_score=confidence,
    )


def make_summary(extraction: InvoiceExtraction) -> str:
    return (
        f"Invoice {extraction.invoice_number} from {extraction.vendor_name} "
        f"dated {extraction.invoice_date} with total {extraction.currency} {extraction.total_amount:.2f}."
    )
