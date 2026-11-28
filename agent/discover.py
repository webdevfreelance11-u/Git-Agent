from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from .client import GitHubClient, GitHubError


def normalize_link(link: str) -> str:
    return str(link).strip().rstrip("/").lower()


def repo_link(repo: dict[str, Any]) -> str:
    return normalize_link(str(repo.get("html_url") or ""))


def search_blob(repo: dict[str, Any]) -> str:
    topics = repo.get("topics") or []
    if isinstance(topics, str):
        topics = [topics]
    parts = [str(repo.get("name") or ""), str(repo.get("full_name") or ""), str(repo.get("description") or "")]
    parts.extend(str(topic) for topic in topics)
    return " ".join(parts).lower()


def build_queries(plan: dict[str, Any], max_queries: int = 27, now: datetime | None = None) -> list[str]:
    filters = plan["filters"]
    term_seeds: list[str] = []
    topic_seeds: list[str] = []
    owner_seeds: list[str] = []
    for term in filters.get("include_terms", []):
        clean = re.sub(r"[^a-zA-Z0-9_.+#-]+", " ", str(term)).strip()
        if clean:
            term_seeds.append(f'"{clean}"' if " " in clean else clean)
    for topic in filters.get("include_topics", []):
        clean = re.sub(r"[^a-zA-Z0-9_-]+", "", str(topic)).strip("-")
        if clean:
            topic_seeds.append(f"topic:{clean}")
    for owner in filters.get("owners_include", []):
        clean = re.sub(r"[^a-zA-Z0-9-]+", "", str(owner))
        if clean:
            owner_seeds.append(f"user:{clean}")
    seeds: list[str] = []
    groups = [term_seeds, topic_seeds, owner_seeds]
    for index in range(max((len(group) for group in groups), default=0)):
        for group in groups:
            if index < len(group):
                seeds.append(group[index])
    if not seeds:
        return []
    now = now or datetime.now(timezone.utc)
    qualifiers: list[str] = []
    min_stars = int(filters.get("min_stars") or 0)
    if min_stars > 0:
        qualifiers.append(f"stars:>={min_stars}")
    months = filters.get("updated_within_months")
    if months:
        cutoff = now - timedelta(days=int(months) * 30)
        qualifiers.append(f"pushed:>={cutoff.date().isoformat()}")
    languages = [str(item) for item in filters.get("languages", []) if str(item)]
    qualifiers.extend(f"language:{language}" for language in languages[:5])
    licenses = [str(item) for item in filters.get("licenses", []) if str(item)]
    qualifiers.extend(f"license:{license_id}" for license_id in licenses[:5])
    if filters.get("skip_forks"):
        qualifiers.append("fork:false")
    if filters.get("skip_archived"):
        qualifiers.append("archived:false")
    return [" ".join([seed, *qualifiers]) for seed in seeds[:max_queries]]


def repo_matches(repo: dict[str, Any], plan: dict[str, Any]) -> tuple[bool, str]:
    filters = plan["filters"]
    blob = search_blob(repo)
    owner = str(repo.get("full_name") or "").split("/", 1)[0].lower()
    full_name = str(repo.get("full_name") or "").lower()
    if filters.get("skip_archived") and repo.get("archived"):
        return False, "archived repository"
    if filters.get("skip_forks") and repo.get("fork"):
        return False, "fork repository"
    stars = repo.get("stargazers_count")
    if stars is not None and int(stars) < int(filters.get("min_stars") or 0):
        return False, f"stars below minimum ({stars})"
    language = repo.get("language")
    allowed_languages = [str(item).lower() for item in filters.get("languages", []) if str(item)]
    if allowed_languages and str(language or "").lower() not in allowed_languages:
        return False, f"language not allowed ({language or 'unknown'})"
    license_id = str((repo.get("license") or {}).get("spdx_id") or "")
    allowed_licenses = [str(item).lower() for item in filters.get("licenses", []) if str(item) is not None]
    if allowed_licenses and license_id.lower() not in allowed_licenses:
        return False, f"license not allowed ({license_id or 'none'})"
    months = filters.get("updated_within_months")
    if months:
        pushed_at = str(repo.get("pushed_at") or repo.get("updated_at") or "")
        if pushed_at:
            try:
                pushed = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
                if pushed.tzinfo is None:
                    pushed = pushed.replace(tzinfo=timezone.utc)
                cutoff = datetime.now(timezone.utc) - timedelta(days=int(months) * 30)
                if pushed.astimezone(timezone.utc) < cutoff:
                    return False, "last updated outside the allowed window"
            except ValueError:
                return False, "invalid last-updated date"
    owners_exclude = {str(item).lower() for item in filters.get("owners_exclude", [])}
    repos_exclude = {normalize_link(item) for item in filters.get("repos_exclude", [])}
    if owner in owners_exclude:
        return False, f"owner excluded ({owner})"
    if full_name in repos_exclude or normalize_link(str(repo.get("html_url") or "")) in repos_exclude:
        return False, f"repository excluded ({full_name})"
    keywords_exclude = [str(item).lower() for item in filters.get("keywords_exclude", []) if str(item)]
    for keyword in keywords_exclude:
        if keyword and keyword in blob:
            return False, f"excluded keyword ({keyword})"
    owners_include = {str(item).lower() for item in filters.get("owners_include", [])}
    include_terms = [str(item).lower() for item in filters.get("include_terms", []) if str(item)]
    include_topics = {str(item).lower() for item in filters.get("include_topics", []) if str(item)}
    topics = {str(item).lower() for item in (repo.get("topics") or [])}
    if not (owners_include or include_terms or include_topics):
        return False, "no include terms in the training profile"
    if owner in owners_include:
        return True, "matches included owner"
    if topics & include_topics:
        return True, "matches included topic"
    for term in include_terms:
        if term in blob:
            return True, f"matches include term ({term})"
    return False, "does not match include terms, topics or owners"


def discover_candidates(
    github: GitHubClient,
    plan: dict[str, Any],
    known_links: list[str],
    max_results: int = 60,
    now: datetime | None = None,
    logger: Callable[[dict[str, Any]], None] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    known = {normalize_link(link) for link in known_links}
    seen: set[str] = set()
    accepted: list[dict[str, Any]] = []
    logs: list[dict[str, Any]] = []

    def record_skip(repo: dict[str, Any], reason: str) -> None:
        entry = {
            "repo_link": repo_link(repo) or str(repo.get("full_name") or ""),
            "category": None,
            "action": "skipped",
            "reason": reason,
        }
        logs.append(entry)
        if logger:
            logger(entry)

    for query in build_queries(plan, now=now):
        try:
            items = github.search_repositories(query, per_page=20)
        except GitHubError as error:
            record_skip({"full_name": query}, f"search failed: {error}")
            continue
        for repo in items:
            link = repo_link(repo)
            if link in seen:
                continue
            seen.add(link)
            if link in known:
                record_skip(repo, "already saved")
                continue
            matches, reason = repo_matches(repo, plan)
            if not matches:
                record_skip(repo, reason)
                continue
            accepted.append(repo)
            if len(accepted) >= max_results:
                return accepted, logs
    return accepted, logs
