"""Pure-Python cost analysis. No LLM calls, so the numbers are deterministic."""

from collections import defaultdict

HIGH_COST_SHARE = 0.25  # a service is "high cost" if it is >= 25% of the total
HIGH_IMPACT_SHARE = (
    0.10  # a recommendation is "high impact" if it saves >= 10% of the total
)


def _sum_by(rows: list[dict], key: str) -> dict[str, float]:
    totals: dict[str, float] = defaultdict(float)
    for row in rows:
        totals[row[key]] += row["cost_inr"]
    return {name: round(cost, 2) for name, cost in totals.items()}


def analyze(profile: dict, billing: list[dict]) -> dict:
    """Analyze the latest billing month against the monthly budget."""
    month = max(r["month"] for r in billing)
    rows = [r for r in billing if r["month"] == month]

    service_costs = dict(
        sorted(_sum_by(rows, "service").items(), key=lambda kv: -kv[1])
    )
    total = round(sum(service_costs.values()), 2)
    budget = profile["budget_inr_per_month"]

    return {
        "billing_month": month,
        "total_monthly_cost": total,
        "budget": budget,
        "budget_variance": round(total - budget, 2),
        "service_costs": service_costs,
        "category_costs": _sum_by(rows, "category"),
        "high_cost_services": {
            name: cost
            for name, cost in service_costs.items()
            if total and cost / total >= HIGH_COST_SHARE
        },
        "is_over_budget": total > budget,
    }


def summarize(analysis: dict, recommendations: list[dict]) -> dict:
    """Summarize savings. Savings per service are capped at what that service costs,
    so overlapping recommendations are not double-counted."""
    savings_by_service: dict[str, float] = defaultdict(float)
    for rec in recommendations:
        savings_by_service[rec["service"]] += rec["potential_savings"]

    service_costs = analysis["service_costs"]
    total_savings = sum(
        min(saved, service_costs.get(service, saved))
        for service, saved in savings_by_service.items()
    )
    total_cost = analysis["total_monthly_cost"]

    return {
        "total_potential_savings": round(total_savings, 2),
        "savings_percentage": round(total_savings / total_cost * 100, 2)
        if total_cost
        else 0.0,
        "recommendations_count": len(recommendations),
        "high_impact_recommendations": sum(
            1
            for rec in recommendations
            if total_cost and rec["potential_savings"] >= HIGH_IMPACT_SHARE * total_cost
        ),
    }
