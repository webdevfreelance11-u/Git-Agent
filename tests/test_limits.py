from __future__ import annotations

from agent.limits import LimitTracker


def test_per_run_limit(plan):
    plan["limits"].max_per_run = 2
    plan["limits"].max_per_day = 10
    tracker = LimitTracker(plan, {"saved": 0})
    assert tracker.can_accept("coding")[0] is True
    tracker.consume("coding")
    assert tracker.can_accept("coding")[0] is True
    tracker.consume("coding")
    allowed, reason = tracker.can_accept("coding")
    assert allowed is False
    assert reason == "max repos per run reached"


def test_per_day_limit_uses_state_counter(plan):
    plan["limits"].max_per_run = 5
    plan["limits"].max_per_day = 3
    tracker = LimitTracker(plan, {"saved": 3})
    allowed, reason = tracker.can_accept("design")
    assert allowed is False
    assert reason == "max repos per day reached"


def test_per_category_limit(plan):
    plan["limits"].max_per_run = 5
    plan["limits"].max_per_day = 10
    plan["limits"].max_per_category_per_day = {"design": 1}
    tracker = LimitTracker(plan, {"saved": 0})
    tracker.consume("design")
    allowed, reason = tracker.can_accept("design")
    assert allowed is False
    assert reason == "max repos per day reached for category design"
    assert tracker.can_accept("coding")[0] is True
