import pytest

from app.errors import SchemaValidationError
from app.schemas import _normalize_provider, validate_billing


def _row(month, category, cost):
    return {
        "month": month,
        "service": "X",
        "category": category,
        "resource_id": "r",
        "region": "ap-south-1",
        "usage_type": "u",
        "usage_quantity": 1,
        "unit": "hours",
        "cost_inr": cost,
        "desc": "d",
    }


def test_missing_category_in_a_month_fails():
    cats = ["compute", "database", "storage", "networking", "monitoring"]
    data = [_row(m, c, 200) for m in ("2025-01", "2025-02", "2025-03") for c in cats]
    data = [
        r
        for r in data
        if not (r["month"] == "2025-03" and r["category"] == "monitoring")
    ]
    data += [_row("2025-03", "compute", 200)] * 3  # keep 12..20 records
    with pytest.raises(SchemaValidationError):
        validate_billing(data, budget=3000)


def test_provider_aliases():
    assert _normalize_provider("Google Cloud Platform (GCP)") == "gcp"
    assert _normalize_provider("Amazon AWS") == "aws"
    assert _normalize_provider("Microsoft Azure") == "azure"
    assert _normalize_provider("DigitalOcean") == "digitalocean"
