# tests/test_extractor.py  (mocked LLM: no network)
import pytest

from app import llm_client, profile_extractor
from app.errors import OptimizerError

GOOD = '{"name":"Shop","budget_inr_per_month":3000,"description":"d","tech_stack":{"backend":"nodejs"},"non_functional_requirements":[]}'


def test_valid(monkeypatch):
    monkeypatch.setattr(llm_client, "call_llm", lambda *a, **k: GOOD)
    assert (
        profile_extractor.extract_profile("A shop tool with budget 3000 per month")[
            "name"
        ]
        == "Shop"
    )


def test_invalid_json_fails_clearly(monkeypatch):
    monkeypatch.setattr(llm_client, "call_llm", lambda *a, **k: "not json")
    with pytest.raises(OptimizerError):
        profile_extractor.extract_profile("A shop tool with budget 3000 per month")
