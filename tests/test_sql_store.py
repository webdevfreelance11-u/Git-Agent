from __future__ import annotations

import json

import pytest

from agent.config import Settings
from agent.dry_run import execute_dry_run
from agent.run import execute_run
from agent.sql_store import SqlStore, open_store
from tests.conftest import FakeGitHub, rich_repo


@pytest.fixture
def store(tmp_path, profile_data):
    training = tmp_path / "training.json"
    training.write_text(json.dumps(profile_data), encoding="utf-8")
    return SqlStore(tmp_path / "data" / "collected_repos.sql", training)


def test_settings_default_to_sql_output(tmp_path):
    settings = Settings.from_env(env={}, dotenv_path=tmp_path / "missing.env")
    settings.validate()
    assert settings.sql_file == "data/collected_repos.sql"
    assert isinstance(open_store(settings), SqlStore)


def test_store_creates_schema_and_categories(store):
    sql = store.sql_path.read_text(encoding="utf-8")
    assert "CREATE TABLE IF NOT EXISTS repositories_design" in sql
    assert "CREATE TABLE IF NOT EXISTS repositories_ai" in sql
    assert "CREATE TABLE IF NOT EXISTS repo_index" in sql
    assert "'design', 'Design', 'repositories_design', 1, 1" in sql


def test_store_starts_active(store):
    config = store.get_config()
    assert config.state == "active"
    assert config.paused is False
    assert config.profile is not None
    assert config.known_links == []


def test_store_ingest_appends_sql_and_deduplicates(store):
    record = {
        "name": "sample/repo",
        "link": "https://github.com/sample/repo",
        "installing": ["pip install sample"],
        "description": "O'Brien tool",
        "tags": ["cli"],
        "category": "coding",
        "missing_fields": [],
    }
    first = store.ingest(record)
    assert first["ok"] is True
    sql = store.sql_path.read_text(encoding="utf-8")
    assert "INSERT INTO repositories_coding" in sql
    assert "https://github.com/sample/repo" in sql
    assert "O''Brien tool" in sql
    assert "INSERT INTO repo_index" in sql
    assert store.get_config().known_links == ["https://github.com/sample/repo"]
    docs = json.loads(store.docs_path.read_text(encoding="utf-8"))
    assert docs[0]["link"] == record["link"]
    second = store.ingest(record)
    assert second["duplicate"] is True
    assert sql == store.sql_path.read_text(encoding="utf-8")


def test_run_writes_complete_sql(store, context):
    github = FakeGitHub(
        [rich_repo(1), rich_repo(2)],
        {"readme": context["readme"], "files": context["files"], "tree": context["tree"]},
    )
    result = execute_run(store, github)
    assert result["status"] == "done"
    sql = store.sql_path.read_text(encoding="utf-8")
    assert sql.count("INSERT INTO repositories_") == 2
    assert "INSERT INTO agent_logs" in sql
    assert "INSERT INTO training_profile" in sql
    assert "INSERT INTO agent_state" in sql
    state = json.loads(store.state_path.read_text(encoding="utf-8"))
    assert state["last_run"]
    assert len(state["known_links"]) == 2
    assert len(json.loads(store.docs_path.read_text(encoding="utf-8"))) == 2


def test_dry_run_writes_preview(store, context):
    github = FakeGitHub(
        [rich_repo(1), rich_repo(2), rich_repo(3)],
        {"readme": context["readme"], "files": context["files"], "tree": context["tree"]},
    )
    result = execute_dry_run(store, github, job_id="preview")
    assert result["status"] == "done"
    preview = store.sql_path.parent / "previews" / "preview.json"
    assert preview.is_file()
    assert json.loads(preview.read_text(encoding="utf-8"))["samples"]
