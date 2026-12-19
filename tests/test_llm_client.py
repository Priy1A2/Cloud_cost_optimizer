# tests/test_llm_client.py
import pytest

from app.errors import LLMOutputError
from app.llm_client import extract_json


def test_plain_json():
    assert extract_json('{"a": 1}') == {"a": 1}


def test_fenced_json():
    assert extract_json('Here:\n```json\n{"a": 1}\n```') == {"a": 1}


def test_garbage_raises():
    with pytest.raises(LLMOutputError):
        extract_json("sorry, I cannot do that")
