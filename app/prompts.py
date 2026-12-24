def render(template: str, **values) -> str:
    for key, val in values.items():
        template = template.replace(f"<<{key}>>", str(val))
    return template


PROFILE_SYSTEM = """You are a strict JSON API. You extract structured project data from text.
Output ONLY one JSON object. No markdown, no commentary."""

PROFILE_USER = """Extract a project profile from the description below.

Return exactly this JSON shape:
{
  "name": "short project name (string)",
  "budget_inr_per_month": 0,
  "description": "1-2 sentence summary of the project (string)",
  "tech_stack": {"frontend": "react", "backend": "nodejs"},
  "non_functional_requirements": ["scalability"]
}

Rules:
- budget_inr_per_month: a NUMBER in INR per month taken from the text. If no budget is stated, use null. NEVER invent one.
- tech_stack: keys are layers (frontend, backend, database, proxy, hosting, storage, monitoring, analytics, ...). Values are lowercase technology names. Include only technologies mentioned or clearly implied.
- non_functional_requirements: list of short strings. Use [] if none are mentioned.
- Do not add any other keys.

DESCRIPTION:
<<DESCRIPTION>>
"""


BILLING_SYSTEM = """You are a strict JSON API that generates realistic synthetic cloud billing data.
Output ONLY a JSON array. No markdown, no commentary."""

BILLING_USER = """Generate mock cloud billing records for this project.

PROJECT PROFILE:
<<PROFILE_JSON>>

Generate records for exactly these months: <<MONTHS>>.
Each month must have 5 or 6 records (15-18 total).

Each record is an object with exactly these keys:
{"month": "YYYY-MM", "service": "...", "category": "...", "resource_id": "...",
 "region": "...", "usage_type": "...", "usage_quantity": 0, "unit": "...",
 "cost_inr": 0, "desc": "..."}

Rules:
- category must be one of: compute, database, storage, networking, monitoring.
  Every month must contain ALL five categories at least once.
- Use real service names of the hosting provider in the profile (default to AWS if none), matching the tech stack
  (e.g. EC2, RDS, S3, CloudFront, CloudWatch).
- BUDGET: the sum of cost_inr for each month must be between <<LOW>> and <<HIGH>> INR (budget is <<BUDGET>> INR/month).
  Make some months slightly over budget and some slightly under.
- Costs, quantities and units must be realistic and consistent (e.g. 720 hours for a server running all month).
- Costs vary slightly month to month. resource_id is a plausible id that includes the project's theme.
- cost_inr and usage_quantity are numbers, not strings.
- If a resource's cost changes between months, its usage_quantity must change proportionally. Keep a consistent unit price per resource.
- Cost shares must be realistic for the workload. Compute and data transfer usually dominate
  for video and API-heavy platforms; storage and CDN rarely exceed compute unless the stack is storage-heavy.
"""


REC_SYSTEM = """You are a senior cloud FinOps consultant and a strict JSON API.
Output ONLY one JSON object. No markdown, no commentary."""

REC_USER = """Suggest cost optimizations.

PROJECT PROFILE:
<<PROFILE_JSON>>

COST ANALYSIS (computed, trust these numbers):
<<ANALYSIS_JSON>>

Return exactly:
{"recommendations": [
  {"title": "...", "service": "...", "current_cost": 0, "potential_savings": 0,
   "recommendation_type": "...", "description": "...",
   "implementation_effort": "low|medium|high", "risk_level": "low|medium|high",
   "steps": ["...", "..."], "cloud_providers": ["AWS", "Azure", "GCP"]}
]}

Rules:
- Between 6 and 10 recommendations.
- "service" MUST be copied exactly from this list: <<SERVICE_NAMES>>.
- current_cost = that service's cost from the analysis. potential_savings must be <= current_cost.
- recommendation_type must be one of: right_sizing, reserved_pricing, free_tier, open_source, alternative_provider, optimization, architecture.
- Must be multi-cloud: cover AWS, Azure, GCP and open-source/free-tier options across the list.
- Include at least one open_source recommendation (a free alternative to a paid service used).
- Prioritise the highest-cost services. Each recommendation needs 2-4 concrete steps.
- If the project is over budget, savings should be enough to bring it near the budget.
- cloud_providers must list only the providers where the recommendation applies. When listing another provider, name its equivalent service in the steps.
- Respect the profile's non-functional requirements. If data residency is required, any
  migration step must name a region in that country. Do not assume resources the profile never mentions.
"""
