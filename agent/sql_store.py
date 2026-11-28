from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import Settings
from .models import AgentConfig, CategoryRule, RepoRecord, TrainingProfile
from .trainer import profile_fingerprint


class StoreError(RuntimeError):
    pass


_TABLE_RE = re.compile(r"^[a-z][a-z0-9_]{1,31}$")


def _quote(value: Any) -> str:
    if value is None:
        return "NULL"
    text = str(value)
    text = text.replace("\\", "\\\\").replace("'", "''")
    text = text.replace("\n", "\\n").replace("\r", "\\r").replace("\0", "\\0").replace("\x1a", "\\Z")
    return "'" + text + "'"


def _json(value: Any) -> str:
    if value is None:
        return "NULL"
    return _quote(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


def _datetime(value: Any) -> str:
    text = str(value or "").strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        parsed = datetime.now(timezone.utc)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return _quote(parsed.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"))


def _table_name(slug: str) -> str:
    if not _TABLE_RE.fullmatch(slug):
        raise StoreError(f"invalid category slug: {slug}")
    return f"repositories_{slug}"


def _version(profile: TrainingProfile) -> int:
    return int.from_bytes(
        hashlib.sha256(profile_fingerprint(profile).encode("utf-8")).digest()[:4],
        "big",
    ) & 0x7FFFFFFF


class SqlStore:
    def __init__(self, sql_file: str | Path = "data/collected_repos.sql", training_file: str | Path = "training.json") -> None:
        self.sql_path = Path(sql_file)
        self.training_path = Path(training_file)
        self.state_path = self.sql_path.parent / "agent_state.json"
        self.docs_path = self.sql_path.parent.parent / "docs" / "data.json"
        self.profile = self._load_profile()
        self._write_header()

    def close(self) -> None:
        return None

    def __enter__(self) -> "SqlStore":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def get_config(self) -> AgentConfig:
        self.profile = self._load_profile()
        state = self._read_state()
        today = datetime.now(timezone.utc).date().isoformat()
        if state.get("date") != today:
            state = {**state, "date": today, "saved": 0, "per_category": {}, "day_runs": 0}
        return AgentConfig(
            state="active",
            paused=False,
            profile=self.profile,
            categories=self._categories(),
            today={
                "date": today,
                "saved": int(state.get("saved") or 0),
                "per_category": dict(state.get("per_category") or {}),
            },
            known_links=[str(link) for link in (state.get("known_links") or [])],
            training_version=_version(self.profile),
            last_run=state.get("last_run"),
        )

    def ingest(self, record: RepoRecord | dict[str, Any]) -> dict[str, Any]:
        payload = record.model_dump(mode="json") if isinstance(record, RepoRecord) else dict(record)
        link = str(payload.get("link") or "").strip().rstrip("/")
        if not link:
            return {"ok": False, "reason": "missing repository link"}
        state = self._read_state()
        known = [str(item) for item in (state.get("known_links") or [])]
        if link.lower() in {item.lower() for item in known}:
            return {"ok": False, "duplicate": True, "reason": "duplicate link"}
        category = str(payload.get("category") or "other")
        table = _table_name(category)
        training_version = payload.get("training_version") or _version(self.profile)
        collected_at = _datetime(payload.get("collected_at"))
        values = [
            _quote(payload.get("name") or ""),
            _quote(link),
            _json(payload.get("installing")),
            _quote(payload.get("description")),
            _json(payload.get("tags") or []),
            _quote(category),
            _quote(payload.get("language")),
            "NULL" if payload.get("stars") is None else str(int(payload["stars"])),
            _quote(payload.get("license")),
            _json(payload.get("missing_fields") or []),
            str(int(training_version)),
            collected_at,
        ]
        updates = ", ".join(
            f"{column} = VALUES({column})"
            for column in (
                "name", "installing", "description", "tags", "category", "language",
                "stars", "license", "missing_fields", "training_version", "collected_at",
            )
        )
        self._append(
            f"INSERT INTO {table} (name, link, installing, description, tags, category, language, stars, license, missing_fields, training_version, collected_at)\n"
            f"VALUES ({', '.join(values)})\n"
            f"ON DUPLICATE KEY UPDATE {updates};\n\n"
            f"INSERT INTO repo_index (link, category, table_name, table_id)\n"
            f"SELECT {_quote(link)}, {_quote(category)}, {_quote(table)}, id FROM {table} WHERE link = {_quote(link)}\n"
            f"ON DUPLICATE KEY UPDATE category = VALUES(category), table_name = VALUES(table_name), table_id = VALUES(table_id);\n\n"
        )
        known.append(link)
        state["known_links"] = known
        self._write_state(state)
        self._update_docs(payload, link)
        return {"ok": True, "id": link, "category": category}

    def send_logs(self, run_id: str, entries: list[dict[str, Any]]) -> dict[str, Any]:
        if not entries:
            return {}
        rows = []
        for entry in entries:
            action = str(entry.get("action") or "skipped")
            if action not in {"saved", "skipped", "failed"}:
                action = "skipped"
            rows.append(
                "("
                + ", ".join(
                    [
                        _quote(run_id),
                        _quote(entry.get("repo_link")),
                        _quote(entry.get("category")),
                        _quote(action),
                        _quote(entry.get("reason")),
                        _datetime(entry.get("timestamp")),
                    ]
                )
                + ")"
            )
        self._append(
            "INSERT INTO agent_logs (run_id, repo_link, category, action, reason, timestamp)\nVALUES\n"
            + ",\n".join(rows)
            + ";\n\n"
        )
        return {"ok": True}

    def run_event(
        self,
        event: str,
        run_id: str,
        counts: dict[str, Any] | None = None,
        job_id: str | None = None,
    ) -> dict[str, Any]:
        if event != "end":
            return {"ok": True}
        state = self._read_state()
        timestamp = datetime.now(timezone.utc).isoformat()
        state["last_run"] = timestamp
        state["last_run_id"] = run_id
        state["last_counts"] = dict(counts or {})
        state["runs"] = int(state.get("runs") or 0) + 1
        if job_id:
            state["last_job_id"] = job_id
        self._write_state(state)
        profile_json = _json(json.loads(self.profile.model_dump_json()))
        version = _version(self.profile)
        self._append(
            f"INSERT INTO training_profile (id, profile, approved_version) VALUES (1, {profile_json}, {version})\n"
            f"ON DUPLICATE KEY UPDATE profile = VALUES(profile), approved_version = VALUES(approved_version);\n\n"
            f"INSERT INTO training_versions (id, profile, note, approved_at) VALUES ({version}, {profile_json}, 'Generated by GitHub Actions', NOW())\n"
            f"ON DUPLICATE KEY UPDATE profile = VALUES(profile), note = VALUES(note);\n\n"
            f"INSERT INTO agent_state (id, state, paused, last_run, next_run) VALUES (1, 'active', 0, {_datetime(timestamp)}, NULL)\n"
            f"ON DUPLICATE KEY UPDATE state = 'active', paused = 0, last_run = VALUES(last_run);\n\n"
        )
        return {"ok": True}

    def dry_run_result(self, job_id: str, result: dict[str, Any]) -> dict[str, Any]:
        path = self.sql_path.parent / "previews" / f"{job_id or 'dry_run'}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"ok": True}

    def _categories(self) -> list[CategoryRule]:
        rules = list(self.profile.categories)
        if not any(rule.slug == "other" for rule in rules):
            rules.append(CategoryRule(slug="other", label="Other", threshold=0, position=99))
        return rules

    def _load_profile(self) -> TrainingProfile:
        try:
            payload = json.loads(self.training_path.read_text(encoding="utf-8"))
            return TrainingProfile.model_validate(payload)
        except (OSError, ValueError, TypeError) as error:
            raise StoreError(f"cannot read training profile {self.training_path}: {error}") from error

    def _write_header(self) -> None:
        if self.sql_path.is_file() and self.sql_path.stat().st_size > 0:
            return
        self.sql_path.parent.mkdir(parents=True, exist_ok=True)
        rules = self._categories()
        table_sql = "\n\n".join(self._table_sql(_table_name(rule.slug)) for rule in rules)
        header = (
            "SET NAMES utf8mb4;\n\n"
            "CREATE TABLE IF NOT EXISTS rka_categories (\n"
            "  id INT AUTO_INCREMENT PRIMARY KEY,\n"
            "  slug VARCHAR(64) NOT NULL UNIQUE,\n"
            "  label VARCHAR(128) NOT NULL,\n"
            "  table_name VARCHAR(128) NOT NULL UNIQUE,\n"
            "  position INT NOT NULL DEFAULT 0,\n"
            "  enabled TINYINT(1) NOT NULL DEFAULT 1\n"
            ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;\n\n"
            + table_sql
            + "\n\nCREATE TABLE IF NOT EXISTS repo_index (\n"
            "  id BIGINT AUTO_INCREMENT PRIMARY KEY,\n"
            "  link VARCHAR(500) NOT NULL UNIQUE,\n"
            "  category VARCHAR(64) NOT NULL,\n"
            "  table_name VARCHAR(128) NOT NULL,\n"
            "  table_id BIGINT NOT NULL,\n"
            "  INDEX idx_repo_index_category (category)\n"
            ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;\n\n"
            "CREATE TABLE IF NOT EXISTS training_profile (\n"
            "  id INT PRIMARY KEY,\n"
            "  profile JSON NOT NULL,\n"
            "  approved_version INT NULL,\n"
            "  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP\n"
            ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;\n\n"
            "CREATE TABLE IF NOT EXISTS training_versions (\n"
            "  id INT AUTO_INCREMENT PRIMARY KEY,\n"
            "  profile JSON NOT NULL,\n"
            "  note VARCHAR(255) NULL,\n"
            "  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,\n"
            "  approved_at DATETIME NULL\n"
            ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;\n\n"
            "CREATE TABLE IF NOT EXISTS agent_state (\n"
            "  id INT PRIMARY KEY,\n"
            "  state VARCHAR(20) NOT NULL DEFAULT 'untrained',\n"
            "  paused TINYINT(1) NOT NULL DEFAULT 1,\n"
            "  last_run DATETIME NULL,\n"
            "  next_run DATETIME NULL\n"
            ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;\n\n"
            "CREATE TABLE IF NOT EXISTS agent_logs (\n"
            "  id BIGINT AUTO_INCREMENT PRIMARY KEY,\n"
            "  run_id VARCHAR(64) NULL,\n"
            "  repo_link VARCHAR(500) NULL,\n"
            "  category VARCHAR(64) NULL,\n"
            "  action ENUM('saved','skipped','failed') NOT NULL,\n"
            "  reason TEXT NULL,\n"
            "  timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,\n"
            "  INDEX idx_agent_logs_timestamp (timestamp),\n"
            "  INDEX idx_agent_logs_category (category),\n"
            "  INDEX idx_agent_logs_action (action)\n"
            ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;\n\n"
            "INSERT IGNORE INTO rka_categories (slug, label, table_name, position, enabled) VALUES\n"
            + ",\n".join(
                f"  ({_quote(rule.slug)}, {_quote(rule.label or rule.slug.title())}, {_quote(_table_name(rule.slug))}, {int(rule.position)}, 1)"
                for rule in rules
            )
            + ";\n\n"
        )
        self.sql_path.write_text(header, encoding="utf-8")

    def _table_sql(self, table: str) -> str:
        return (
            f"CREATE TABLE IF NOT EXISTS {table} (\n"
            "  id BIGINT AUTO_INCREMENT PRIMARY KEY,\n"
            "  name VARCHAR(255) NOT NULL,\n"
            "  link VARCHAR(500) NOT NULL UNIQUE,\n"
            "  installing JSON NULL,\n"
            "  description TEXT NULL,\n"
            "  tags JSON NULL,\n"
            "  category VARCHAR(64) NOT NULL,\n"
            "  language VARCHAR(128) NULL,\n"
            "  stars INT NULL,\n"
            "  license VARCHAR(64) NULL,\n"
            "  missing_fields JSON NULL,\n"
            "  training_version INT NULL,\n"
            "  collected_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,\n"
            f"  INDEX idx_{table}_category (category),\n"
            f"  INDEX idx_{table}_language (language),\n"
            f"  INDEX idx_{table}_collected (collected_at)\n"
            ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;"
        )

    def _append(self, sql: str) -> None:
        self._write_header()
        with self.sql_path.open("a", encoding="utf-8") as handle:
            handle.write(sql)

    def _read_state(self) -> dict[str, Any]:
        if not self.state_path.is_file():
            return {}
        try:
            state = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        return state if isinstance(state, dict) else {}

    def _write_state(self, state: dict[str, Any]) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def _update_docs(self, payload: dict[str, Any], link: str) -> None:
        records: list[dict[str, Any]] = []
        if self.docs_path.is_file():
            try:
                loaded = json.loads(self.docs_path.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    records = [item for item in loaded if isinstance(item, dict)]
            except (OSError, json.JSONDecodeError):
                records = []
        records = [
            item for item in records
            if str(item.get("link") or "").rstrip("/").lower() != link.lower()
        ]
        records.append(
            {
                "name": payload.get("name") or link,
                "link": link,
                "installing": payload.get("installing") or [],
                "description": payload.get("description") or "",
                "tags": payload.get("tags") or [],
                "category": payload.get("category") or "other",
                "language": payload.get("language"),
                "stars": payload.get("stars"),
                "license": payload.get("license"),
                "missing_fields": payload.get("missing_fields") or [],
                "training_version": payload.get("training_version"),
                "collected_at": payload.get("collected_at"),
            }
        )
        records.sort(key=lambda item: str(item.get("collected_at") or ""), reverse=True)
        self.docs_path.parent.mkdir(parents=True, exist_ok=True)
        self.docs_path.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def open_store(settings: Settings) -> SqlStore:
    return SqlStore(settings.sql_file, settings.training_file)
