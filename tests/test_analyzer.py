from app.analyzer import analyze, summarize

PROFILE = {"budget_inr_per_month": 1000}
BILLING = [
    {"month": "2025-01", "service": "EC2", "category": "compute", "cost_inr": 999},
    {"month": "2025-02", "service": "EC2", "category": "compute", "cost_inr": 800},
    {"month": "2025-02", "service": "S3", "category": "storage", "cost_inr": 400},
]


def test_uses_latest_month_and_variance():
    a = analyze(PROFILE, BILLING)
    assert a["total_monthly_cost"] == 1200
    assert a["budget_variance"] == 200 and a["is_over_budget"]


def test_savings_capped_per_service():
    a = analyze(PROFILE, BILLING)
    recs = [
        {"service": "S3", "potential_savings": 300},
        {"service": "S3", "potential_savings": 300},
    ]
    assert summarize(a, recs)["total_potential_savings"] == 400  # capped at S3 cost
