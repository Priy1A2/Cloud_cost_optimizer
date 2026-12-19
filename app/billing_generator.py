import json
from datetime import date

from .llm_client import call_llm_json
from .prompts import BILLING_SYSTEM, BILLING_USER, render
from .schemas import validate_billing


def last_n_months(n: int = 3) -> list[str]:
    """Reference: the n most recent COMPLETED months, oldest first."""
    y, m = date.today().year, date.today().month
    out = []
    for _ in range(n):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        out.append(f"{y}-{m:02d}")
    return list(reversed(out))


def generate_billing(profile: dict) -> list[dict]:
    budget = profile["budget_inr_per_month"]
    # Logic 1: months = last_n_months(3)
    months = last_n_months(3)
    # Logic 2: prompt = render(BILLING_USER, PROFILE_JSON=json.dumps(profile, indent=2),
    #          MONTHS=", ".join(months), BUDGET=budget, LOW=int(budget*0.8), HIGH=int(budget*1.2))
    prompt = render(
        BILLING_USER,
        PROFILE_JSON=json.dumps(profile, indent=2),
        MONTHS=", ".join(months),
        BUDGET=budget,
        LOW=int(budget * 0.8),
        HIGH=int(budget * 1.2),
    )

    # Logic 3: validator must take only (data) -> use a lambda: lambda d: validate_billing(d, budget)
    validator = lambda d: validate_billing(d, budget, months)
    # Logic 4: return call_llm_json(BILLING_SYSTEM, prompt, <validator>)
    return call_llm_json(BILLING_SYSTEM, prompt, validator)
