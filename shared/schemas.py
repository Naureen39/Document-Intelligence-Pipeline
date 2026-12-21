from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class InvoiceExtraction(BaseModel):
    document_type: str = Field(default="invoice")
    invoice_number: str
    invoice_date: str
    vendor_name: str
    currency: str
    total_amount: float

    due_date: str | None = None
    tax_amount: float | None = None
    line_items: list[dict[str, Any]] | None = None
    po_number: str | None = None
    billing_address: str | None = None
    shipping_address: str | None = None
    payment_terms: str | None = None
    confidence_score: float | None = Field(default=None, ge=0.0, le=1.0)


class JobCreateResponse(BaseModel):
    job_id: str
    status: str


class JobResultResponse(BaseModel):
    job_id: str
    status: str
    summary: str | None = None
    extraction: InvoiceExtraction | None = None
    error: str | None = None


class JobListItem(BaseModel):
    job_id: str
    status: str
    summary: str | None = None
    created_at: datetime | None = None


class JobListResponse(BaseModel):
    count: int
    jobs: list[JobListItem]
