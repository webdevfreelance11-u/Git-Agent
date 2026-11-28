from __future__ import annotations

from agent.discover import build_queries, discover_candidates, normalize_link, repo_matches
from tests.conftest import FakeGitHub, rich_repo


def test_build_queries_uses_only_profile_filters(plan):
    queries = build_queries(plan)
    assert queries
    tokens = ['"web scraping"', '"design system"', '"machine learning"', "topic:web-scraping", "topic:design-system", "topic:machine-learning"]
    assert all(any(token in query for token in tokens) for query in queries)
    assert all("stars:>=10" in query for query in queries)
    assert all("language:Python" in query for query in queries)


def test_build_queries_empty_without_seeds(plan):
    plan["filters"]["include_terms"] = []
    plan["filters"]["include_topics"] = []
    plan["filters"]["owners_include"] = []
    assert build_queries(plan) == []


def test_filter_matching(plan, fresh_repo):
    matches, reason = repo_matches(fresh_repo, plan)
    assert matches is True
    assert "included topic" in reason or "include term" in reason

    low_stars = dict(fresh_repo, stargazers_count=1)
    assert repo_matches(low_stars, plan)[0] is False

    wrong_language = dict(fresh_repo, language="Rust")
    assert repo_matches(wrong_language, plan)[0] is False


def test_exclusion_rules(plan, fresh_repo):
    assert repo_matches(dict(fresh_repo, fork=True), plan)[0] is False
    assert repo_matches(dict(fresh_repo, archived=True), plan)[0] is False

    plan["filters"]["owners_exclude"] = ["sample"]
    assert repo_matches(fresh_repo, plan)[0] is False

    plan["filters"]["owners_exclude"] = []
    plan["filters"]["repos_exclude"] = ["sample/scraping-kit"]
    assert repo_matches(fresh_repo, plan)[0] is False

    plan["filters"]["repos_exclude"] = []
    plan["filters"]["keywords_exclude"] = ["scraping"]
    assert repo_matches(fresh_repo, plan)[0] is False


def test_discover_skips_existing_and_logs_reasons(plan, fresh_repo):
    github = FakeGitHub([fresh_repo, dict(fresh_repo, name="other", html_url="https://github.com/sample/other", topics=[], description="nothing relevant")])
    candidates, logs = discover_candidates(github, plan, [normalize_link(fresh_repo["html_url"])])
    assert candidates == []
    assert any("already saved" in entry["reason"] for entry in logs)
    assert any("does not match" in entry["reason"] for entry in logs)


def test_discover_accepts_matching_repo(plan):
    repo = rich_repo()
    github = FakeGitHub([repo])
    candidates, logs = discover_candidates(github, plan, [])
    assert len(candidates) == 1
    assert logs == []
