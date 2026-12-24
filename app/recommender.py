import json

from .analyzer import analyze, summarize
from .llm_client import call_llm_json
from .prompts import REC_SYSTEM, REC_USER, render
from .schemas import validate_recommendations


def generate_report(profile: dict, billing: list[dict]) -> dict:
    analysis = analyze(profile, billing)
    prompt = render(
        REC_USER,
        PROFILE_JSON=json.dumps(profile, indent=2),
        ANALYSIS_JSON=json.dumps(analysis, indent=2),
        SERVICE_NAMES=", ".join(analysis["service_costs"]),
    )

    data = call_llm_json(REC_SYSTEM, prompt, validate_recommendations)
    recs = _clean(data["recommendations"], analysis)
    return {
        "project_name": profile["name"],
        "analysis": analysis,
        "recommendations": recs,
        "summary": summarize(analysis, recs),
    }


def _clean(recs: list[dict], analysis: dict) -> list[dict]:
    for rec in recs:
        if rec["service"] in analysis["service_costs"]:
            rec["current_cost"] = analysis["service_costs"][rec["service"]]
        rec["potential_savings"] = round(
            float(max(0, min(rec["potential_savings"], rec["current_cost"]))), 2
        )
    return sorted(recs, key=lambda x: x["potential_savings"], reverse=True)
