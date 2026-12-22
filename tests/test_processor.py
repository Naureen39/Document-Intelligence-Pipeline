from pathlib import Path

import pytest

from worker.app.processor import extract_invoice, make_summary

SAMPLE = Path(__file__).resolve().parent.parent / "sample_data" / "invoice_1.txt"


def test_sample_invoice_fields():
    result = extract_invoice(SAMPLE.read_text())
    assert result.invoice_number == "INV-1001"
    assert result.vendor_name == "Acme Corporation"
    assert result.invoice_date == "2026-03-01"
    assert result.due_date == "2026-03-31"
    assert result.currency == "USD"
    assert result.tax_amount == pytest.approx(120.50)
    assert result.total_amount == pytest.approx(1200.50)


def test_defaults_when_nothing_matches():
    result = extract_invoice("hello world")
    assert result.invoice_number == "UNKNOWN"
    assert result.vendor_name == "UNKNOWN_VENDOR"
    assert result.invoice_date == "1970-01-01"
    assert result.total_amount == 0.0
    assert result.due_date is None
    assert result.tax_amount is None


def test_currency_is_upper_cased():
    result = extract_invoice("Invoice #A1\nCurrency: eur\nTotal: 10")
    assert result.currency == "EUR"


def test_summary_text():
    result = extract_invoice(SAMPLE.read_text())
    summary = make_summary(result)
    assert "INV-1001" in summary
    assert "Acme Corporation" in summary
    assert "USD 1200.50" in summary


def test_vendor_stops_at_next_field_on_one_line():
    text = "Invoice #INV-1001 From: Acme Corporation Invoice Date: 2026-03-01 Currency: USD Total Amount Due: 1200.50"
    result = extract_invoice(text)
    assert result.vendor_name == "Acme Corporation"
    assert result.invoice_date == "2026-03-01"
    assert result.total_amount == pytest.approx(1200.50)


def test_vendor_on_its_own_line_still_works():
    result = extract_invoice("Invoice #A2\nVendor: Blue Ridge Supplies, Inc.\nTotal: 99.00")
    assert result.vendor_name == "Blue Ridge Supplies, Inc."


SAMPLE_2 = Path(__file__).resolve().parent.parent / "sample_data" / "invoice_2.txt"


def test_second_sample_has_po_and_terms():
    result = extract_invoice(SAMPLE_2.read_text())
    assert result.invoice_number == "INV-2044"
    assert result.vendor_name == "Blue Ridge Supplies, Inc."
    assert result.currency == "EUR"
    assert result.po_number == "PO-7731"
    assert result.payment_terms == "Net 30"
    assert result.total_amount == pytest.approx(545.00)


def test_purchase_order_spelled_out():
    result = extract_invoice("Invoice #B7\nPurchase Order #4500012\nTotal: 10")
    assert result.po_number == "4500012"


def test_po_box_is_not_a_po_number():
    result = extract_invoice("Invoice #B8\nFrom: Acme Ltd, PO Box 12\nTotal: 10")
    assert result.po_number is None


def test_missing_po_and_terms_are_none():
    result = extract_invoice("Invoice #B9\nTotal: 10")
    assert result.po_number is None
    assert result.payment_terms is None


def test_confidence_for_complete_invoice():
    assert extract_invoice(SAMPLE_2.read_text()).confidence_score == pytest.approx(1.0)


def test_confidence_for_first_sample():
    assert extract_invoice(SAMPLE.read_text()).confidence_score == pytest.approx(0.9)


def test_confidence_is_zero_when_nothing_found():
    assert extract_invoice("hello world").confidence_score == 0.0


def test_confidence_grows_with_more_fields():
    few = extract_invoice("Invoice #C1").confidence_score
    more = extract_invoice("Invoice #C1\nTotal: 10\nCurrency: USD").confidence_score
    assert 0.0 < few < more <= 1.0
