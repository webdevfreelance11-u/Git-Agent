from __future__ import annotations

from agent.dry_run import execute_dry_run
from agent.models import AgentConfig
from agent.run import execute_run
from tests.conftest import FakeGitHub, FakeHost, rich_repo


def test_run_refuses_untrained(active_config):
    config = AgentConfig(state="untrained", paused=False, profile=None)
    host = FakeHost(config)
    github = FakeGitHub([rich_repo()])
    result = execute_run(host, github)
    assert result["status"] == "skipped"
    assert result["reason"] == "untrained"
    assert host.ingested == []
    assert github.searches == []


def test_run_refuses_paused(active_config):
    config = active_config.model_copy(update={"paused": True})
    host = FakeHost(config)
    github = FakeGitHub([rich_repo()])
    result = execute_run(host, github)
    assert result["reason"] == "paused"
    assert host.ingested == []


def test_run_saves_valid_repositories(active_config, context):
    host = FakeHost(active_config)
    github = FakeGitHub(
        [rich_repo(1), rich_repo(2), rich_repo(3)],
        {"readme": context["readme"], "files": context["files"], "tree": context["tree"]},
    )
    result = execute_run(host, github)
    assert result["status"] == "done"
    assert len(host.ingested) == 3
    assert result["counts"]["saved"] == 3
    assert [event["event"] for event in host.events] == ["start", "end"]
    assert any(entry["action"] == "saved" for entry in host.logs[0])


def test_run_stops_at_per_run_limit(active_config, context):
    active_config.profile.limits.max_per_run = 1
    host = FakeHost(active_config)
    github = FakeGitHub(
        [rich_repo(1), rich_repo(2), rich_repo(3)],
        {"readme": context["readme"], "files": context["files"], "tree": context["tree"]},
    )
    result = execute_run(host, github)
    assert len(host.ingested) == 1
    assert result["counts"]["saved"] == 1


def test_run_stops_at_per_day_limit_from_state(active_config, context):
    active_config.today = {"saved": 12, "per_category": {}}
    host = FakeHost(active_config)
    github = FakeGitHub(
        [rich_repo(1)],
        {"readme": context["readme"], "files": context["files"], "tree": context["tree"]},
    )
    result = execute_run(host, github)
    assert host.ingested == []
    assert result["counts"]["saved"] == 0


def test_dry_run_writes_nothing_and_posts_preview(active_config, context):
    training = active_config.model_copy(update={"state": "training", "paused": True})
    host = FakeHost(training)
    github = FakeGitHub(
        [rich_repo(1, "web-scraping"), rich_repo(2, "design-system"), rich_repo(3, "llm")],
        {"readme": context["readme"], "files": context["files"], "tree": context["tree"]},
    )
    result = execute_dry_run(host, github, job_id="dry_test")
    assert result["status"] == "done"
    assert host.ingested == []
    assert len(host.dry_results) == 1
    assert host.dry_results[0]["job_id"] == "dry_test"
    samples = result["samples"]
    assert len(samples) == 3
    assert len({sample["category"] for sample in samples}) == 3
    assert all("classification_reason" in sample for sample in samples)
