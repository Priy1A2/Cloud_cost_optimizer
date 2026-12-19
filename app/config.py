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

# Per-provider environment variable names and defaults.
PROVIDERS = {
    "huggingface": {
        "key_var": "HF_TOKEN",
        "model_var": "HF_MODEL",
        "url_var": "HF_API_URL",
        "default_model": "meta-llama/Llama-3.1-8B-Instruct",
        "default_url": "https://router.huggingface.co/v1/chat/completions",
    },
    "groq": {
        "key_var": "GROQ_API_KEY",
        "model_var": "GROQ_MODEL",
        "url_var": "GROQ_API_URL",
        "default_model": "openai/gpt-oss-20b",
        "default_url": "https://api.groq.com/openai/v1/chat/completions",
    },
}
DEFAULT_PROVIDER = "huggingface"


@dataclass(frozen=True)
class Settings:
    provider: str
    api_key: str
    model: str
    api_url: str
    timeout: int
    max_tokens: int


def get_settings() -> Settings:
    """Read the active provider's settings from .env."""
    load_dotenv(BASE_DIR / ".env")

    provider = os.getenv("LLM_PROVIDER", DEFAULT_PROVIDER).strip().lower()
    if provider not in PROVIDERS:
        raise ConfigError(
            f"Unknown LLM_PROVIDER '{provider}'. Choose one of: {', '.join(PROVIDERS)}"
        )
    cfg = PROVIDERS[provider]

    api_key = (os.getenv(cfg["key_var"]) or "").strip()
    if not api_key:
        raise ConfigError(f"{cfg['key_var']} missing in .env (provider: {provider})")

    try:
        timeout = int(os.getenv("LLM_TIMEOUT", "90"))
        max_tokens = int(os.getenv("LLM_MAX_TOKENS", "4096"))
    except ValueError as e:
        raise ConfigError(
            "LLM_TIMEOUT and LLM_MAX_TOKENS in .env must be whole numbers"
        ) from e

    return Settings(
        provider=provider,
        api_key=api_key,
        model=os.getenv(cfg["model_var"], cfg["default_model"]).strip(),
        api_url=os.getenv(cfg["url_var"], cfg["default_url"]).strip(),
        timeout=timeout,
        max_tokens=max_tokens,
    )
