from __future__ import annotations

import copy
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from agent.models import AgentConfig, CategoryRule, TrainingProfile
from agent.trainer import build_plan

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def profile_data() -> dict[str, Any]:
    return json.loads((ROOT / "training.example.json").read_text(encoding="utf-8"))


@pytest.fixture
def profile(profile_data: dict[str, Any]) -> TrainingProfile:
    return TrainingProfile.model_validate(profile_data)


@pytest.fixture
def plan(profile: TrainingProfile) -> dict[str, Any]:
    created = build_plan(profile)
    created["training_version"] = 7
    return created


@pytest.fixture
def fresh_repo() -> dict[str, Any]:
    return {
        "name": "scraping-kit",
        "full_name": "sample/scraping-kit",
        "html_url": "https://github.com/sample/scraping-kit",
        "description": "A web scraping toolkit with reusable parsers and a small command line interface",
        "topics": ["web-scraping", "python"],
        "language": "Python",
        "stargazers_count": 250,
        "license": {"spdx_id": "MIT"},
        "pushed_at": datetime.now(timezone.utc).isoformat(),
        "fork": False,
        "archived": False,
    }


@pytest.fixture
def readme() -> str:
    return """# About
This toolkit solves the problem of collecting structured data from public web pages without writing a new parser for every site. It keeps configuration small and predictable.

## Architecture
The architecture separates fetching, parsing and storage into three clear layers. Each layer exposes a narrow interface so a new source can be added without touching the pipeline or the command line tool.

## Features
The main modules include a scheduler, a parser registry, a storage adapter and a command line entry point. Every module can be replaced independently by an application that needs different behaviour.

## How it works
A caller supplies a configuration file, the scheduler queues the target pages, the parser registry turns responses into records and the storage adapter writes validated results to the configured destination.

## Usage
Install dependencies and then run the command with a configuration file.

```bash
pip install -r requirements.txt
python -m scrapingkit run config.yml
```
"""


@pytest.fixture
def context(fresh_repo: dict[str, Any], readme: str) -> dict[str, Any]:
    return {
        "repo": fresh_repo,
        "readme": readme,
        "files": {"requirements.txt": "httpx\npydantic\n"},
        "tree": ["README.md", "scrapingkit", "tests", "pyproject.toml"],
    }


@pytest.fixture
def active_config(profile: TrainingProfile) -> AgentConfig:
    return AgentConfig(
        state="active",
        paused=False,
        profile=profile,
        draft_profile=profile,
        categories=profile.categories,
        training_version=7,
        known_links=[],
        today={},
        last_run=None,
    )


class FakeHost:
    def __init__(
        self,
        config: AgentConfig | None = None,
        ingest_result: dict[str, Any] | None = None,
        config_error: Exception | None = None,
    ) -> None:
        self.config = config
        self.ingest_result = ingest_result or {"ok": True, "id": 1}
        self.config_error = config_error
        self.ingested: list[dict[str, Any]] = []
        self.logs: list[list[dict[str, Any]]] = []
        self.events: list[dict[str, Any]] = []
        self.dry_results: list[dict[str, Any]] = []

    def get_config(self) -> AgentConfig:
        if self.config_error:
            raise self.config_error
        assert self.config is not None
        return self.config

    def ingest(self, record: dict[str, Any]) -> dict[str, Any]:
        self.ingested.append(record)
        return self.ingest_result

    def send_logs(self, run_id: str, entries: list[dict[str, Any]]) -> dict[str, Any]:
        self.logs.append(entries)
        return {"ok": True}

    def run_event(self, event: str, run_id: str, counts: dict[str, Any] | None = None, job_id: str | None = None) -> dict[str, Any]:
        self.events.append({"event": event, "run_id": run_id, "counts": counts, "job_id": job_id})
        return {"ok": True}

    def dry_run_result(self, job_id: str, result: dict[str, Any]) -> dict[str, Any]:
        self.dry_results.append({"job_id": job_id, "result": result})
        return {"ok": True}


class FakeGitHub:
    def __init__(self, repositories: list[dict[str, Any]] | None = None, base_context: dict[str, Any] | None = None) -> None:
        self.repositories = repositories or []
        self.base_context = base_context or {}
        self.searches: list[str] = []

    def search_repositories(self, query: str, per_page: int = 20, page: int = 1) -> list[dict[str, Any]]:
        self.searches.append(query)
        return list(self.repositories)

    def build_context(self, repo: dict[str, Any]) -> dict[str, Any]:
        return {
            "repo": repo,
            "readme": self.base_context.get("readme", ""),
            "files": self.base_context.get("files", {}),
            "tree": self.base_context.get("tree", []),
        }


def category_rules() -> list[CategoryRule]:
    return [
        CategoryRule(slug="design", label="Design", threshold=2, position=1, keywords=["css"], topics=["design-system"], languages=["CSS"]),
        CategoryRule(slug="coding", label="Coding", threshold=2, position=2, keywords=["cli"], topics=["cli"], languages=["Python"]),
        CategoryRule(slug="ai", label="AI", threshold=2, position=3, keywords=["machine learning"], topics=["llm"], languages=["Python"]),
        CategoryRule(slug="other", label="Other", threshold=0, position=4),
    ]


def rich_repo(index: int = 1, topic: str = "web-scraping") -> dict[str, Any]:
    return {
        "name": f"scraping-kit-{index}",
        "full_name": f"sample/scraping-kit-{index}",
        "html_url": f"https://github.com/sample/scraping-kit-{index}",
        "description": "A web scraping toolkit with reusable parsers and a command line interface",
        "topics": [topic],
        "language": "Python",
        "stargazers_count": 200 + index,
        "license": {"spdx_id": "MIT"},
        "pushed_at": datetime.now(timezone.utc).isoformat(),
        "fork": False,
        "archived": False,
    }


def copy_value(value: Any) -> Any:
    return copy.deepcopy(value)
