"""All LLM communication lives here. Nothing else imports requests."""

import json
import re
from collections.abc import Callable
from typing import Any

import requests

from .config import get_settings
from .errors import LLMError, LLMOutputError

STRICT_SUFFIX = (
    "\n\nYour previous answer was rejected: {error}\n"
    "Return ONLY valid JSON. No markdown fences, no comments, no explanation. "
    "Follow the schema and rules exactly."
)


def call_llm(system: str, user: str, temperature: float = 0.2) -> str:
    """One chat-completion call. Returns the raw text of the reply."""
    s = get_settings()
    headers = {
        "Authorization": f"Bearer {s.api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": s.model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
        "max_tokens": s.max_tokens,
    }
    try:
        resp = requests.post(
            s.api_url, headers=headers, json=payload, timeout=s.timeout
        )
    except requests.RequestException as e:
        raise LLMError(f"Could not reach the LLM service: {e}") from e

    if resp.status_code == 429:
        raise LLMError(
            "Rate limit reached. Wait a minute, or switch model/provider in .env."
        )

    if resp.status_code != 200:
        raise LLMError(f"LLM API returned HTTP {resp.status_code}: {resp.text[:300]}")

    try:
        choice = resp.json()["choices"][0]
        if choice.get("finish_reason") == "length":
            raise LLMError("LLM reply was cut off. Raise LLM_MAX_TOKENS in .env.")
        return choice["message"]["content"]
    except (KeyError, IndexError, ValueError) as e:
        raise LLMError("Unexpected response format from LLM API") from e


def extract_json(text: str) -> Any:
    """Parse JSON even if the model wrapped it in ```json fences or added chatter."""
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    starts = [i for i in (text.find("{"), text.find("[")) if i != -1]
    end = max(text.rfind("}"), text.rfind("]"))
    if not starts or end <= min(starts):
        raise LLMOutputError("LLM response contained no JSON")
    try:
        return json.loads(text[min(starts) : end + 1])
    except json.JSONDecodeError as e:
        raise LLMOutputError(f"LLM returned invalid JSON: {e}") from e


def call_llm_json(
    system: str, user: str, validate: Callable[[Any], None], retries: int = 1
) -> Any:
    """Call -> parse -> validate. On failure retry with a stricter prompt that includes the error."""
    last_error = ""
    for attempt in range(retries + 1):
        prompt = user if attempt == 0 else user + STRICT_SUFFIX.format(error=last_error)
        raw = call_llm(system, prompt, temperature=0.2 if attempt == 0 else 0.0)
        try:
            data = extract_json(raw)
            validate(data)  # must raise LLMOutputError/SchemaValidationError if bad
            return data
        except LLMOutputError as e:
            last_error = str(e)
    raise LLMOutputError(
        f"LLM output still invalid after {retries + 1} attempts: {last_error}"
    )
