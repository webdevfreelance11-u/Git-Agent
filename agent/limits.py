from __future__ import annotations

from typing import Any


class LimitTracker:
    def __init__(self, plan: dict[str, Any], today: dict[str, Any] | None = None) -> None:
        self.limits = plan["limits"]
        self.category_rules = list(plan.get("category_rules") or [])
        self.today = today or {}
        self.run_used = 0
        self.day_used = int(self.today.get("saved") or 0)
        self.per_category = {
            str(key): int(value or 0)
            for key, value in (self.today.get("per_category") or {}).items()
        }

    def category_limit(self, category: str) -> int:
        configured = self.limits.max_per_category_per_day.get(category)
        if configured is None:
            for rule in self.category_rules:
                if rule.slug == category:
                    configured = rule.daily_limit
                    break
        return int(configured if configured is not None else self.limits.max_per_day)

    def can_accept(self, category: str) -> tuple[bool, str]:
        if self.run_used >= int(self.limits.max_per_run):
            return False, "max repos per run reached"
        if self.day_used >= int(self.limits.max_per_day):
            return False, "max repos per day reached"
        limit = self.category_limit(category)
        if self.per_category.get(category, 0) >= limit:
            return False, f"max repos per day reached for category {category}"
        return True, "ok"

    def consume(self, category: str) -> None:
        self.run_used += 1
        self.day_used += 1
        self.per_category[category] = self.per_category.get(category, 0) + 1

    def counts(self) -> dict[str, Any]:
        return {"run": self.run_used, "day": self.day_used, "per_category": dict(self.per_category)}
