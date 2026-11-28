from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from typing import Any, Callable

from .classifier import classify
from .client import GitHubClient, GitHubError
from .collector import build_record
from .config import Settings
from .discover import discover_candidates, repo_link
from .sql_store import SqlStore, StoreError, open_store
from .trainer import build_plan
from .validator import validate_record


def execute_dry_run(
    host: SqlStore,
    github: GitHubClient,
    job_id: str | None = None,
    logger: Callable[[str], None] = print,
    max_candidates: int = 30,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "status": "failed",
        "job_id": job_id,
        "samples": [],
        "skipped": [],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        config = host.get_config()
    except StoreError as error:
        result["reason"] = f"store unreachable: {error}"
        if job_id:
            try:
                host.dry_run_result(job_id, result)
            except StoreError:
                pass
        return result
    profile = config.draft_profile or config.profile
    if profile is None:
        result["reason"] = "untrained"
        if job_id:
            try:
                host.dry_run_result(job_id, result)
            except StoreError:
                pass
        return result
    result["training_version"] = config.training_version
    try:
        plan = build_plan(profile, config.categories)
    except Exception as error:
        result["reason"] = f"invalid training profile: {error}"
        if job_id:
            try:
                host.dry_run_result(job_id, result)
            except StoreError:
                pass
        return result
    plan["training_version"] = config.training_version
    skipped: list[dict[str, Any]] = []
    try:
        candidates, discovery_logs = discover_candidates(github, plan, [], max_results=max_candidates)
        skipped.extend(discovery_logs)
        valid: list[dict[str, Any]] = []
        for repo in candidates:
            link = repo_link(repo)
            try:
                context = github.build_context(repo)
            except GitHubError as error:
                skipped.append({"repo_link": link, "reason": f"could not collect repository files: {error}"})
                continue
            category, reason = classify(repo, context, plan)
            record = build_record(context, plan, category, reason)
            ok, errors, parsed = validate_record(record, plan)
            if not ok or parsed is None:
                skipped.append({"repo_link": link, "reason": "; ".join(errors), "category": category})
                continue
            sample = parsed.model_dump(mode="json")
            sample["classification_reason"] = reason
            valid.append(sample)
        chosen: list[dict[str, Any]] = []
        used_categories: set[str] = set()
        for sample in valid:
            if sample["category"] not in used_categories:
                chosen.append(sample)
                used_categories.add(sample["category"])
                if len(chosen) >= 3:
                    break
        for sample in valid:
            if len(chosen) >= 3:
                break
            if sample not in chosen:
                chosen.append(sample)
        result.update({"status": "done", "samples": chosen, "skipped": skipped[:30], "candidates": len(candidates)})
        logger(f"dry run produced {len(chosen)} samples from {len(candidates)} candidates")
    except Exception as error:
        result["reason"] = f"dry run aborted: {error}"
        logger(f"dry run aborted: {error}")
    if job_id:
        try:
            host.dry_run_result(job_id, result)
        except StoreError as error:
            logger(f"dry run could not post its result: {error}")
    return result


def main(argv: list[str] | None = None) -> int:
    settings = Settings.from_env()
    try:
        settings.validate()
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    job_id = os.environ.get("DRY_RUN_JOB_ID") or ""
    with open_store(settings) as store, GitHubClient(settings.github_token) as github:
        result = execute_dry_run(store, github, job_id or None)
    return 0 if result["status"] == "done" else 1


if __name__ == "__main__":
    raise SystemExit(main())

