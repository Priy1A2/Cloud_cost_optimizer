import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

from .errors import ConfigError

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
EXPORT_DIR = DATA_DIR / "exports"

DESCRIPTION_FILE = DATA_DIR / "project_description.txt"
PROFILE_FILE = DATA_DIR / "project_profile.json"
BILLING_FILE = DATA_DIR / "mock_billing.json"
REPORT_FILE = DATA_DIR / "cost_optimization_report.json"


@dataclass(frozen=True)
class Settings:
    hf_token: str
    model: str
    api_url: str
    timeout: int
    max_tokens: int


def get_settings() -> Settings:

    load_dotenv(BASE_DIR / ".env")

    hf_token = (os.getenv("HF_TOKEN") or "").strip()
    if not hf_token:
        raise ConfigError("HF_TOKEN missing in .env")

    hf_model = os.getenv("HF_MODEL", "meta-llama/Llama-3.1-8B-Instruct").strip()
    hf_api_url = os.getenv(
        "HF_API_URL", "https://router.huggingface.co/v1/chat/completions"
    ).strip()

    try:
        llm_timeout = int(os.getenv("LLM_TIMEOUT", "90"))
        llm_max_tokens = int(os.getenv("LLM_MAX_TOKENS", "4096"))
    except ValueError as e:
        raise ConfigError(
            "LLM_TIMEOUT and LLM_MAX_TOKENS in .env must be whole numbers"
        ) from e

    return Settings(
        hf_token=hf_token,
        model=hf_model,
        api_url=hf_api_url,
        timeout=llm_timeout,
        max_tokens=llm_max_tokens,
    )
