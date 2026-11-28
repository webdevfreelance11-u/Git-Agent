from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def load_dotenv(path: str | Path = ".env") -> dict[str, str]:
    values: dict[str, str] = {}
    file_path = Path(path)
    if not file_path.is_file():
        return values
    for raw_line in file_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


@dataclass(frozen=True)
class Settings:
    github_token: str = ""
    training_file: str = "training.json"
    sql_file: str = "data/collected_repos.sql"

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None, dotenv_path: str | Path = ".env") -> "Settings":
        values = load_dotenv(dotenv_path)
        keys = {"GH_API_TOKEN", "GITHUB_TOKEN", "RKA_TRAINING_FILE", "RKA_SQL_FILE"}
        values.update({k: v for k, v in os.environ.items() if k in keys})
        if env is not None:
            values.update(env)
        return cls(
            github_token=values.get("GH_API_TOKEN") or values.get("GITHUB_TOKEN", ""),
            training_file=values.get("RKA_TRAINING_FILE") or "training.json",
            sql_file=values.get("RKA_SQL_FILE") or "data/collected_repos.sql",
        )

    def validate(self) -> None:
        return None
