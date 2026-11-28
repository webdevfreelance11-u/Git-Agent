from __future__ import annotations

from datetime import datetime, timedelta, timezone

from agent.models import AgentConfig, TrainingProfile
from agent.trainer import build_plan, can_run, validate_profile, version_changed


def test_refuses_untrained(active_config):
    config = AgentConfig(state="untrained", paused=False, profile=None)
    assert can_run(config) == (False, "untrained")


def test_refuses_training_and_paused(active_config):
    assert can_run(active_config.model_copy(update={"state": "training"})) == (False, "training")
    assert can_run(active_config.model_copy(update={"paused": True})) == (False, "paused")


def test_refuses_before_run_interval(active_config):
    last_run = datetime.now(timezone.utc) - timedelta(minutes=20)
    config = active_config.model_copy(update={"last_run": last_run.isoformat()})
    assert can_run(config) == (False, "run interval has not passed")


def test_allows_after_run_interval(active_config):
    last_run = datetime.now(timezone.utc) - timedelta(hours=2)
    config = active_config.model_copy(update={"last_run": last_run.isoformat()})
    assert can_run(config)[0] is True


def test_training_version_changes(profile_data):
    assert version_changed(None, profile_data) is True
    assert version_changed(profile_data, profile_data) is False
    edited = dict(profile_data)
    edited["include_terms"] = ["web scraping", "new topic"]
    assert version_changed(profile_data, edited) is True


def test_custom_category_added_to_plan(profile_data):
    profile = dict(profile_data)
    profile["categories"] = list(profile_data["categories"]) + [
        {
            "slug": "security", "label": "Security", "threshold": 2, "position": 5,
            "keywords": ["security", "vulnerability"], "topics": ["security"], "languages": ["Python"],
        }
    ]
    plan = build_plan(TrainingProfile.model_validate(profile))
    assert [rule.slug for rule in plan["category_rules"]] == ["design", "coding", "ai", "security", "other"]


def test_other_category_cannot_be_removed(profile_data):
    profile = dict(profile_data)
    profile["categories"] = [rule for rule in profile_data["categories"] if rule["slug"] != "other"]
    plan = build_plan(TrainingProfile.model_validate(profile))
    assert plan["category_rules"][-1].slug == "other"
    assert validate_profile(TrainingProfile.model_validate(profile))
