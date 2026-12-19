from .errors import InputError
from .llm_client import call_llm_json
from .prompts import PROFILE_SYSTEM, PROFILE_USER, render
from .schemas import validate_profile


def _validate(data) -> None:
    if isinstance(data, dict) and data.get("budget_inr_per_month") is None:
        raise InputError("Please mention your monthly budget in the description.")
    validate_profile(data)


def extract_profile(description: str) -> dict:
    if len(description.strip()) < 20:
        raise InputError("Description is too short")
    prompt = render(PROFILE_USER, DESCRIPTION=description.strip())
    return call_llm_json(PROFILE_SYSTEM, prompt, _validate)
