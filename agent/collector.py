from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

COMMAND_RE = re.compile(
    r"^(git clone|pip(?:3)? install|python(?:3)? -m pip install|uv (?:pip|sync|add)|poetry install|"
    r"pipenv install|conda install|npm (?:install|i|ci|add)|yarn (?:install|add)|pnpm (?:install|add|i)|"
    r"composer (?:install|require)|go (?:get|mod download|mod install|install)|cargo (?:add|install|build)|"
    r"bundle install|gem install|make(?: \w+)?|docker (?:run|compose|build)|"
    r"brew install|apt(?:-get)? install|curl |wget )(?:\s|$)",
    re.IGNORECASE,
)
DERIVED_COMMANDS: dict[str, str] = {
    "requirements.txt": "pip install -r requirements.txt",
    "pyproject.toml": "pip install .",
    "setup.py": "pip install .",
    "package.json": "npm install",
    "go.mod": "go mod download",
    "Cargo.toml": "cargo build",
    "composer.json": "composer install",
    "Gemfile": "bundle install",
    "Makefile": "make",
}
SECTION_ALIASES: dict[str, tuple[str, ...]] = {
    "problem": ("problem", "about", "introduction", "intro", "overview", "why", "motivation"),
    "architecture": ("architecture", "design", "structure", "technical"),
    "modules": ("modules", "features", "components", "project structure", "folder structure", "packages"),
    "how_it_works": ("how it works", "how it works?", "workflow", "process", "internals", "implementation"),
    "usage": ("usage", "getting started", "quick start", "quickstart", "examples", "installation", "install"),
}


def fenced_commands(readme: str) -> list[str]:
    commands: list[str] = []
    in_block = False
    for line in readme.splitlines():
        if line.strip().startswith("```"):
            in_block = not in_block
            continue
        if not in_block:
            continue
        candidate = line.strip().lstrip("$> ").strip()
        if not candidate or len(candidate) > 220:
            continue
        if "<" in candidate or "your-" in candidate.lower() or "..." in candidate:
            continue
        if COMMAND_RE.match(candidate):
            commands.append(candidate)
    return commands


def build_install_steps(readme: str, files: dict[str, str]) -> list[str] | None:
    steps: list[str] = []
    for command in fenced_commands(readme):
        if command not in steps:
            steps.append(command)
    for path in files:
        command = DERIVED_COMMANDS.get(path)
        if command and command not in steps:
            steps.append(command)
    return steps or None


def split_sections(readme: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current = "problem"
    for line in readme.splitlines():
        heading = re.match(r"^\s{0,3}#{1,6}\s+(.*?)\s*$", line)
        if heading:
            current = heading.group(1).strip().lower().replace("*", "")
            sections.setdefault(current, [])
            continue
        if line.strip():
            sections.setdefault(current, []).append(line)
    return sections


def clean_text(lines: list[str], limit: int = 1800) -> str:
    text = "\n".join(lines)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit].strip()


def build_description(
    repo: dict[str, Any],
    context: dict[str, Any],
    required_sections: list[str],
) -> str | None:
    sections = split_sections(str(context.get("readme") or ""))
    found: dict[str, str] = {}
    for key, aliases in SECTION_ALIASES.items():
        for heading, lines in sections.items():
            if any(alias == heading or alias in heading for alias in aliases):
                content = clean_text(lines)
                if content:
                    found.setdefault(key, content)
                    break
    if not found.get("problem") and repo.get("description"):
        found["problem"] = str(repo["description"]).strip()
    if not found.get("modules"):
        paths = []
        for path in context.get("tree") or []:
            if "/" not in str(path) and not str(path).startswith("."):
                paths.append(str(path))
        if paths:
            found["modules"] = "Top-level directories and files: " + ", ".join(sorted(paths)[:25])
    if not found.get("usage") and context.get("files"):
        steps = build_install_steps("", dict(context.get("files") or {}))
        if steps:
            found["usage"] = "Install with: " + "; ".join(steps)
    labels = {
        "problem": "Problem",
        "architecture": "Architecture",
        "modules": "Main modules",
        "how_it_works": "How it works",
        "usage": "Usage",
    }
    parts = [f"{labels.get(key, key)}: {found[key]}" for key in required_sections if found.get(key)]
    return "\n\n".join(parts) or None


def build_record(
    context: dict[str, Any],
    plan: dict[str, Any],
    category: str,
    reason: str,
) -> dict[str, Any]:
    repo = context.get("repo") or {}
    readme = str(context.get("readme") or "")
    files = dict(context.get("files") or {})
    topics = repo.get("topics") or []
    if isinstance(topics, str):
        topics = [topics]
    installing = build_install_steps(readme, files)
    description = build_description(repo, context, list(plan["validation"]["required_sections"]))
    license_id = (repo.get("license") or {}).get("spdx_id") or None
    values: dict[str, Any] = {
        "name": repo.get("full_name") or repo.get("name") or None,
        "link": repo.get("html_url") or None,
        "installing": installing,
        "description": description,
        "tags": [str(topic) for topic in topics][:10],
        "category": category,
        "language": repo.get("language") or None,
        "stars": repo.get("stargazers_count"),
        "license": license_id,
    }
    missing: list[str] = []
    for field, value in values.items():
        if field in {"name", "link", "category"}:
            continue
        if value is None or value == "" or value == []:
            missing.append(field)
    record: dict[str, Any] = {key: values[key] for key in plan["fields"] if key in values}
    record.setdefault("category", category)
    record.setdefault("name", values["name"])
    record.setdefault("link", values["link"])
    record["category"] = category
    record["missing_fields"] = missing
    record["training_version"] = plan.get("training_version")
    record["collected_at"] = datetime.now(timezone.utc).isoformat()
    record["classification_reason"] = reason
    return record
