"""JSON Schemas and business-rule validation for every LLM output."""

from collections import defaultdict
from typing import Any

from jsonschema import Draft7Validator

from .errors import SchemaValidationError

REQUIRED_CATEGORIES = {"compute", "database", "storage", "networking", "monitoring"}
REQUIRED_PROVIDERS = {"aws", "azure", "gcp"}
REC_TYPES = [
    "right_sizing",
    "reserved_pricing",
    "free_tier",
    "open_source",
    "alternative_provider",
    "optimization",
    "architecture",
]
LEVELS = ["low", "medium", "high"]

# Spec limits
MIN_BILLING_RECORDS, MAX_BILLING_RECORDS = 12, 20
MIN_RECOMMENDATIONS, MAX_RECOMMENDATIONS = 6, 10

# A month's total must stay within this band around the budget.
# The prompt asks for a narrower band (0.8-1.2), which leaves the LLM some slack.
BILLING_BUDGET_MIN_RATIO = 0.7
BILLING_BUDGET_MAX_RATIO = 1.3

PROFILE_SCHEMA = {
    "type": "object",
    "required": [
        "name",
        "budget_inr_per_month",
        "description",
        "tech_stack",
        "non_functional_requirements",
    ],
    "properties": {
        "name": {"type": "string", "minLength": 1},
        "budget_inr_per_month": {"type": "number", "exclusiveMinimum": 0},
        "description": {"type": "string"},
        "tech_stack": {"type": "object", "additionalProperties": {"type": "string"}},
        "non_functional_requirements": {"type": "array", "items": {"type": "string"}},
    },
}

BILLING_SCHEMA = {
    "type": "array",
    "minItems": MIN_BILLING_RECORDS,
    "maxItems": MAX_BILLING_RECORDS,
    "items": {
        "type": "object",
        "required": [
            "month",
            "service",
            "category",
            "resource_id",
            "region",
            "usage_type",
            "usage_quantity",
            "unit",
            "cost_inr",
            "desc",
        ],
        "properties": {
            "month": {"type": "string", "pattern": r"^\d{4}-(0[1-9]|1[0-2])$"},
            "service": {"type": "string"},
            "category": {"enum": sorted(REQUIRED_CATEGORIES)},
            "resource_id": {"type": "string"},
            "region": {"type": "string"},
            "usage_type": {"type": "string"},
            "usage_quantity": {"type": "number", "minimum": 0},
            "unit": {"type": "string"},
            "cost_inr": {"type": "number", "minimum": 0},
            "desc": {"type": "string"},
        },
    },
}

RECOMMENDATIONS_SCHEMA = {
    "type": "object",
    "required": ["recommendations"],
    "properties": {
        "recommendations": {
            "type": "array",
            "minItems": MIN_RECOMMENDATIONS,
            "maxItems": MAX_RECOMMENDATIONS,
            "items": {
                "type": "object",
                "required": [
                    "title",
                    "service",
                    "current_cost",
                    "potential_savings",
                    "recommendation_type",
                    "description",
                    "implementation_effort",
                    "risk_level",
                    "steps",
                    "cloud_providers",
                ],
                "properties": {
                    "title": {"type": "string", "minLength": 1},
                    "service": {"type": "string", "minLength": 1},
                    "description": {"type": "string"},
                    "current_cost": {"type": "number", "minimum": 0},
                    "potential_savings": {"type": "number", "minimum": 0},
                    "recommendation_type": {"enum": REC_TYPES},
                    "implementation_effort": {"enum": LEVELS},
                    "risk_level": {"enum": LEVELS},
                    "steps": {
                        "type": "array",
                        "items": {"type": "string"},
                        "minItems": 2,
                    },
                    "cloud_providers": {
                        "type": "array",
                        "items": {"type": "string"},
                        "minItems": 1,
                    },
                },
            },
        }
    },
}


def _normalize_provider(name: str) -> str:
    """Map provider spellings like 'Google Cloud Platform (GCP)' to aws/azure/gcp."""
    key = name.strip().lower()
    if "aws" in key or "amazon" in key:
        return "aws"
    if "azure" in key or "microsoft" in key:
        return "azure"
    if "gcp" in key or "google" in key:
        return "gcp"
    return key


def _check(schema: dict, data: Any) -> None:
    """Run JSON Schema validation and raise one readable error (first 5 problems)."""
    errors = sorted(
        Draft7Validator(schema).iter_errors(data), key=lambda e: list(e.path)
    )
    if errors:
        msgs = [
            f"{'/'.join(map(str, e.path)) or 'root'}: {e.message}" for e in errors[:5]
        ]
        raise SchemaValidationError("; ".join(msgs))


def validate_profile(data: Any) -> None:
    """Validate the project profile produced by the LLM."""
    _check(PROFILE_SCHEMA, data)


def validate_billing(data: Any, budget: float, months: list[str] | None = None) -> None:
    """Validate billing records: shape, expected months, category coverage, budget band."""
    _check(BILLING_SCHEMA, data)

    categories_by_month: dict[str, set] = defaultdict(set)
    totals: dict[str, float] = defaultdict(float)
    for record in data:
        categories_by_month[record["month"]].add(record["category"])
        totals[record["month"]] += record["cost_inr"]

    if months and set(categories_by_month) != set(months):
        raise SchemaValidationError(
            f"billing months must be exactly {months}, got {sorted(categories_by_month)}"
        )

    for month, categories in categories_by_month.items():
        missing = REQUIRED_CATEGORIES - categories
        if missing:
            raise SchemaValidationError(
                f"{month} is missing categories: {sorted(missing)}"
            )

    low, high = BILLING_BUDGET_MIN_RATIO * budget, BILLING_BUDGET_MAX_RATIO * budget
    for month, total in totals.items():
        if not low <= total <= high:
            raise SchemaValidationError(
                f"total for {month} is {total:.0f} INR but must be between "
                f"{low:.0f} and {high:.0f} (budget is {budget:.0f})"
            )


def validate_recommendations(data: Any) -> None:
    """Validate recommendations: shape, open-source option, multi-cloud coverage."""
    _check(RECOMMENDATIONS_SCHEMA, data)
    recs = data["recommendations"]

    if not any(r["recommendation_type"] == "open_source" for r in recs):
        raise SchemaValidationError(
            "at least one recommendation must have recommendation_type 'open_source'"
        )

    providers = {_normalize_provider(p) for r in recs for p in r["cloud_providers"]}
    missing = REQUIRED_PROVIDERS - providers
    if missing:
        raise SchemaValidationError(
            f"recommendations must cover AWS, Azure and GCP; missing: {sorted(missing)}"
        )
