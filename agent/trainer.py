from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

from .models import AgentConfig, CategoryRule, TrainingProfile


class ProfileError(ValueError):
    pass


FIELD_SOURCES: dict[str, str] = {
    "name": "github.repository.full_name",
    "link": "github.repository.html_url",
    "installing": "github.readme.code_blocks + dependency_manifests",
    "description": "github.readme.sections + github.repository.description",
    "tags": "github.repository.topics",
    "category": "classifier",
    "language": "github.repository.language",
    "stars": "github.repository.stargazers_count",
    "license": "github.repository.license.spdx_id",
}


def normalize_profile(profile: TrainingProfile | dict[str, Any]) -> dict[str, Any]:
    if isinstance(profile, TrainingProfile):
        return json.loads(profile.model_dump_json())
    return TrainingProfile.model_validate(profile).model_dump(mode="json")


def profile_fingerprint(profile: TrainingProfile | dict[str, Any]) -> str:
    return json.dumps(normalize_profile(profile), sort_keys=True, separators=(",", ":"))


def version_changed(previous: TrainingProfile | dict[str, Any] | None, current: TrainingProfile | dict[str, Any]) -> bool:
    if previous is None:
        return True
    return profile_fingerprint(previous) != profile_fingerprint(current)


def validate_profile(profile: TrainingProfile) -> list[str]:
    errors: list[str] = []
    if not (profile.include_terms or profile.include_topics or profile.owners_include):
        errors.append("at least one include term, topic or owner is required")
    slugs = [rule.slug for rule in profile.categories]
    if len(slugs) != len(set(slugs)):
        errors.append("category slugs must be unique")
    if "other" not in slugs:
        errors.append("the other category cannot be removed")
    if profile.limits.max_per_run < 1:
        errors.append("max_per_run must be at least 1")
    if profile.limits.max_per_day < profile.limits.max_per_run:
        errors.append("max_per_day cannot be smaller than max_per_run")
    if profile.limits.run_interval_hours < 1:
        errors.append("run_interval_hours must be at least 1")
    for rule in profile.categories:
        if rule.slug != "other" and rule.threshold < 0:
            errors.append(f"threshold for {rule.slug} cannot be negative")
    return errors


def build_plan(profile: TrainingProfile, categories: list[CategoryRule] | None = None) -> dict[str, Any]:
    profile = profile.model_copy(deep=True)
    rules: list[CategoryRule] = []
    seen: set[str] = set()
    source_rules = list(profile.categories) + list(categories or [])
    for rule in source_rules:
        if rule.slug in seen:
            continue
        seen.add(rule.slug)
        rules.append(rule.model_copy(deep=True))
    if not any(rule.slug == "other" for rule in rules):
        rules.append(CategoryRule(slug="other", label="Other", threshold=0, position=99))
    rules.sort(key=lambda rule: (rule.slug == "other", rule.position, rule.slug))
    profile.categories = rules
    errors = validate_profile(profile)
    if errors:
        raise ProfileError("; ".join(errors))
    fields = profile.fields or list(FIELD_SOURCES)
    return {
        "profile": profile,
        "fields": {name: {"source": FIELD_SOURCES.get(name, "unknown"), "required": name in {"name", "link", "category", "description"}} for name in fields},
        "filters": {
            "include_terms": profile.include_terms,
            "include_topics": profile.include_topics,
            "languages": profile.languages,
            "min_stars": profile.min_stars,
            "updated_within_months": profile.updated_within_months,
            "licenses": profile.licenses,
            "owners_include": profile.owners_include,
            "owners_exclude": profile.owners_exclude,
            "repos_exclude": profile.repos_exclude,
            "keywords_exclude": profile.keywords_exclude,
            "skip_forks": profile.skip_forks,
            "skip_archived": profile.skip_archived,
        },
        "category_rules": rules,
        "validation": {
            "link_must_be_github": True,
            "install_steps_must_be_real_commands": True,
            "description_min_words": profile.description_rules.min_words,
            "required_sections": profile.description_rules.required_sections,
            "category_must_be_registered": True,
        },
        "limits": profile.limits,
        "missing_data": profile.missing_data,
        "description_rules": profile.description_rules,
        "training_version": None,
    }


def parse_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def can_run(config: AgentConfig, now: datetime | None = None) -> tuple[bool, str]:
    now = now or datetime.now(timezone.utc)
    if config.state == "untrained":
        return False, "untrained"
    if config.state == "training":
        return False, "training"
    if config.state != "active":
        return False, f"state is {config.state}"
    if config.paused:
        return False, "paused"
    if config.profile is None:
        return False, "no approved profile"
    last_run = parse_timestamp(config.last_run)
    interval = timedelta(hours=max(1, config.profile.limits.run_interval_hours))
    if last_run and now - last_run < interval:
        return False, "run interval has not passed"
    return True, "ok"
