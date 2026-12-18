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
