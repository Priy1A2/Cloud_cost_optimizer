import json
from pathlib import Path
from typing import Any

from .errors import MissingFileError, OptimizerError


def read_text(path: Path) -> str:
    if not path.exists():
        raise MissingFileError(f"{path.name} not found. Run the earlier step first.")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def read_json(path: Path) -> Any:
    if not path.exists():
        raise MissingFileError(f"{path.name} not found. Run the earlier step first.")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise OptimizerError(f"{path.name} contains invalid JSON.") from e


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
