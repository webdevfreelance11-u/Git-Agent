from __future__ import annotations

from agent.classifier import classify
from tests.conftest import category_rules, rich_repo


def plan_with_rules():
    return {"category_rules": category_rules()}


def test_classifies_design():
    repo = rich_repo(topic="design-system")
    repo["language"] = "CSS"
    slug, reason = classify(repo, {"readme": "A design system with css variables."}, plan_with_rules())
    assert slug == "design"
    assert "above threshold" in reason


def test_classifies_coding():
    repo = rich_repo(topic="cli")
    slug, reason = classify(repo, {"readme": "A cli for developers."}, plan_with_rules())
    assert slug == "coding"
    assert "language=python" in reason.lower()


def test_classifies_ai():
    repo = rich_repo(topic="llm")
    slug, reason = classify(repo, {"readme": "Machine learning model tooling."}, plan_with_rules())
    assert slug == "ai"


def test_falls_back_to_other():
    repo = rich_repo(topic="gardening")
    repo["language"] = "Rust"
    slug, reason = classify(repo, {"readme": "A simple plant diary."}, plan_with_rules())
    assert slug == "other"
    assert "fallback to other" in reason


def test_ties_break_in_design_coding_ai_order():
    repo = rich_repo()
    repo["topics"] = ["design-system", "cli", "llm"]
    repo["language"] = None
    rules = [rule.model_copy(update={"keywords": []}) for rule in category_rules()]
    slug, _ = classify(repo, {"readme": ""}, {"category_rules": rules})
    assert slug == "design"
