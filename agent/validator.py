from __future__ import annotations

import re
from typing import Any

from pydantic import ValidationError

from .collector import COMMAND_RE
from .models import RepoRecord

LINK_RE = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/?$")
SECTION_LABELS = {
    "problem": "problem:",
    "architecture": "architecture:",
    "modules": "main modules:",
    "how_it_works": "how it works:",
    "usage": "usage:",
}


def validate_record(data: dict[str, Any], plan: dict[str, Any]) -> tuple[bool, list[str], RepoRecord | None]:
    errors: list[str] = []
    try:
        record = RepoRecord.model_validate(data)
    except ValidationError as error:
        return False, [item["msg"] for item in error.errors()], None
    if not LINK_RE.fullmatch(record.link):
        errors.append("link must be a valid https://github.com/owner/repo URL")
    if not record.name:
        errors.append("name is required")
    slugs = {rule.slug for rule in plan["category_rules"]}
    if record.category not in slugs:
        errors.append(f"category must be one of {sorted(slugs)}")
    if not record.description:
        errors.append("description is required and must come from the README or repository metadata")
    else:
        words = re.findall(r"\b[\w'-]+\b", record.description)
        min_words = int(plan["validation"]["description_min_words"])
        if len(words) < min_words:
            errors.append(f"description has {len(words)} words; minimum is {min_words}")
        lowered = record.description.lower()
        for section in plan["validation"].get("required_sections", []):
            label = SECTION_LABELS.get(section, f"{section}:")
            if label not in lowered:
                errors.append(f"description is missing the {section} section")
    if record.installing:
        for command in record.installing:
            if not COMMAND_RE.match(command):
                errors.append(f"install command is not a recognized command: {command}")
            if "<" in command or "your-" in command.lower():
                errors.append(f"install command contains a placeholder: {command}")
    missing = set(record.missing_fields)
    optional_values = {
        "installing": record.installing,
        "description": record.description,
        "language": record.language,
        "stars": record.stars,
        "license": record.license,
    }
    for field, value in optional_values.items():
        empty = value is None or value == "" or value == []
        if empty and field not in missing and plan["fields"].get(field, {}).get("required"):
            errors.append(f"{field} is required but missing")
    for field in missing:
        if optional_values.get(field) not in (None, "", []):
            errors.append(f"{field} is listed in missing_fields but has a value")
    return not errors, errors, record
