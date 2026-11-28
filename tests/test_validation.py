from __future__ import annotations

from agent.collector import build_record
from agent.validator import validate_record


def test_valid_record_from_real_context(context, plan):
    record = build_record(context, plan, "coding", "coding scored 8")
    ok, errors, parsed = validate_record(record, plan)
    assert ok, errors
    assert parsed is not None
    assert parsed.link == "https://github.com/sample/scraping-kit"
    assert parsed.category == "coding"
    assert "pip install -r requirements.txt" in (parsed.installing or [])


def test_validation_rejects_non_github_link(context, plan):
    record = build_record(context, plan, "coding", "reason")
    record["link"] = "https://example.com/sample/repo"
    ok, errors, _ = validate_record(record, plan)
    assert not ok
    assert any("github.com" in error for error in errors)


def test_validation_rejects_short_description(context, plan):
    record = build_record(context, plan, "coding", "reason")
    record["description"] = "Problem: too short"
    ok, errors, _ = validate_record(record, plan)
    assert not ok
    assert any("minimum is 100" in error for error in errors)


def test_validation_rejects_invented_install_command(context, plan):
    record = build_record(context, plan, "coding", "reason")
    record["installing"] = ["do something magical"]
    ok, errors, _ = validate_record(record, plan)
    assert not ok
    assert any("recognized command" in error for error in errors)


def test_validation_rejects_unknown_category(context, plan):
    record = build_record(context, plan, "coding", "reason")
    record["category"] = "unknown"
    ok, errors, _ = validate_record(record, plan)
    assert not ok
    assert any("category must be one of" in error for error in errors)
