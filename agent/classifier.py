from __future__ import annotations

import re
from typing import Any


def _matches(text: str, phrase: str) -> bool:
    phrase = phrase.strip().lower()
    if not phrase:
        return False
    return bool(re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text))


def classification_text(repo: dict[str, Any], context: dict[str, Any] | None = None) -> tuple[str, set[str]]:
    topics_raw = repo.get("topics") or []
    if isinstance(topics_raw, str):
        topics_raw = [topics_raw]
    topics = {str(topic).lower() for topic in topics_raw}
    readme = str((context or {}).get("readme") or "")[:30000]
    text = " ".join(
        [
            str(repo.get("name") or ""),
            str(repo.get("description") or ""),
            " ".join(sorted(topics)),
            str(repo.get("language") or ""),
            readme,
        ]
    ).lower()
    return text, topics


def classify(
    repo: dict[str, Any],
    context: dict[str, Any] | None,
    plan: dict[str, Any],
) -> tuple[str, str]:
    text, topics = classification_text(repo, context)
    language = str(repo.get("language") or "").lower()
    scores: list[tuple[float, int, str, str]] = []
    details: list[str] = []
    for rule in plan["category_rules"]:
        if rule.slug == "other":
            continue
        topic_hits = sorted(topic for topic in rule.topics if topic.lower() in topics)
        keyword_hits = sorted({keyword for keyword in rule.keywords if _matches(text, keyword)})
        language_hit = bool(language and language in {item.lower() for item in rule.languages})
        score = 3.0 * len(topic_hits) + 1.0 * len(keyword_hits) + (2.0 if language_hit else 0.0)
        parts: list[str] = []
        if topic_hits:
            parts.append("topics=" + ",".join(topic_hits))
        if keyword_hits:
            parts.append("keywords=" + ",".join(keyword_hits[:6]))
        if language_hit:
            parts.append(f"language={language}")
        details.append(f"{rule.slug}={score:g}" + (f" ({'; '.join(parts)})" if parts else ""))
        if score >= float(rule.threshold):
            scores.append((score, rule.position, rule.slug, "; ".join(parts) or "no matching signals"))
    if scores:
        scores.sort(key=lambda item: (-item[0], item[1]))
        score, _, slug, why = scores[0]
        summary = "; ".join(details)
        return slug, f"{slug} scored {score:g} above threshold ({why}); candidates: {summary}"
    return "other", "no category scored above its threshold; fallback to other; candidates: " + "; ".join(details)
