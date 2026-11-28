from __future__ import annotations

import os
import sys
import uuid
from datetime import datetime, timezone
from typing import Any, Callable

from .classifier import classify
from .client import GitHubClient, GitHubError
from .collector import build_record
from .config import Settings
from .discover import discover_candidates, repo_link
from .limits import LimitTracker
from .sql_store import SqlStore, StoreError, open_store
from .models import RepoRecord
from .trainer import build_plan, can_run
from .validator import validate_record


def log_entry(run_id: str, action: str, reason: str, link: str = "", category: str | None = None) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "repo_link": link,
        "category": category,
        "action": action,
        "reason": reason,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def execute_run(
    host: SqlStore,
    github: GitHubClient,
    logger: Callable[[str], None] = print,
    max_candidates: int = 60,
    job_id: str | None = None,
) -> dict[str, Any]:
    run_id = f"run-{uuid.uuid4().hex[:12]}"
    try:
        config = host.get_config()
    except StoreError as error:
        logger(f"run {run_id} failed: cannot read store config: {error}")
        return {"status": "failed", "reason": f"store unreachable: {error}", "run_id": run_id, "saved": [], "skipped": [], "failed": []}

    allowed, reason = can_run(config)
    if not allowed:
        logger(f"run {run_id} skipped: {reason}")
        try:
            host.send_logs(run_id, [log_entry(run_id, "skipped", reason)])
        except StoreError:
            pass
        return {"status": "skipped", "reason": reason, "run_id": run_id, "saved": [], "skipped": [], "failed": []}

    try:
        plan = build_plan(config.profile, config.categories)
    except Exception as error:
        logger(f"run {run_id} failed: invalid training profile: {error}")
        try:
            host.send_logs(run_id, [log_entry(run_id, "failed", f"invalid training profile: {error}")])
        except StoreError:
            pass
        return {"status": "failed", "reason": f"invalid training profile: {error}", "run_id": run_id, "saved": [], "skipped": [], "failed": []}

    plan["training_version"] = config.training_version
    try:
        host.run_event("start", run_id, job_id=job_id)
    except StoreError as error:
        logger(f"run {run_id}: could not record start: {error}")

    logs: list[dict[str, Any]] = []
    saved: list[str] = []
    skipped: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    tracker = LimitTracker(plan, config.today)

    def skip(link: str, why: str, category: str | None = None) -> None:
        skipped.append({"repo_link": link, "reason": why, "category": category})
        logs.append(log_entry(run_id, "skipped", why, link, category))

    def fail(link: str, why: str, category: str | None = None) -> None:
        failed.append({"repo_link": link, "reason": why, "category": category})
        logs.append(log_entry(run_id, "failed", why, link, category))

    try:
        candidates, discovery_logs = discover_candidates(github, plan, config.known_links, max_results=max_candidates)
        for entry in discovery_logs:
            logs.append({**entry, "run_id": run_id, "timestamp": datetime.now(timezone.utc).isoformat()})
            skipped.append({"repo_link": entry["repo_link"], "reason": entry["reason"], "category": None})

        for repo in candidates:
            link = repo_link(repo)
            if (
                tracker.run_used >= int(plan["limits"].max_per_run)
                or tracker.day_used >= int(plan["limits"].max_per_day)
            ):
                break
            try:
                context = github.build_context(repo)
            except GitHubError as error:
                fail(link, f"could not collect repository files: {error}")
                continue
            category, reason = classify(repo, context, plan)
            allowed_category, why = tracker.can_accept(category)
            if not allowed_category:
                skip(link, why, category)
                continue
            record = build_record(context, plan, category, reason)
            valid, errors, parsed = validate_record(record, plan)
            if not valid or parsed is None:
                fail(link, "; ".join(errors), category)
                continue
            try:
                result = host.ingest(parsed.model_dump(mode="json"))
            except StoreError as error:
                fail(link, f"ingest failed: {error}", category)
                continue
            if not result.get("ok", True):
                if result.get("duplicate"):
                    skip(link, str(result.get("reason", "duplicate link")), category)
                else:
                    fail(link, str(result.get("reason", "ingest rejected")), category)
                continue
            tracker.consume(category)
            saved.append(link)
            logs.append(log_entry(run_id, "saved", f"saved in {category}; {reason}", link, category))
    except Exception as error:
        fail("", f"run aborted: {error}")
        logger(f"run {run_id} aborted: {error}")

    counts = {"saved": len(saved), "skipped": len(skipped), "failed": len(failed), **tracker.counts()}
    try:
        host.send_logs(run_id, logs)
    except StoreError as error:
        logger(f"run {run_id}: could not send logs: {error}")
    try:
        host.run_event("end", run_id, counts, job_id=job_id)
    except StoreError as error:
        logger(f"run {run_id}: could not record end: {error}")
    logger(f"run {run_id} finished: {counts}")
    return {"status": "done", "reason": "ok", "run_id": run_id, "saved": saved, "skipped": skipped, "failed": failed, "counts": counts}


def main(argv: list[str] | None = None) -> int:
    settings = Settings.from_env()
    try:
        settings.validate()
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    with open_store(settings) as store, GitHubClient(settings.github_token) as github:
        result = execute_run(store, github, job_id=os.environ.get("RUN_JOB_ID") or None)
    return 0 if result["status"] in {"done", "skipped"} else 1


if __name__ == "__main__":
    raise SystemExit(main())

