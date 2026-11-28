from __future__ import annotations

import httpx
import pytest

from agent.client import GitHubClient, GitHubError


def test_github_client_sends_token_and_version_headers():
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(dict(request.headers))
        return httpx.Response(200, json={"items": [{"full_name": "sample/repo"}]})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        github = GitHubClient("test-token", client=client)
        items = github.search_repositories("topic:cli")
    assert items[0]["full_name"] == "sample/repo"
    assert seen["authorization"] == "Bearer test-token"
    assert seen["x-github-api-version"] == "2022-11-28"


def test_github_client_retries_rate_limit():
    attempts = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        if attempts["count"] == 1:
            return httpx.Response(403, headers={"x-ratelimit-remaining": "0", "retry-after": "0"}, text="limited")
        return httpx.Response(200, json={"items": []})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        github = GitHubClient(client=client, sleep=lambda _: None)
        assert github.search_repositories("topic:cli") == []
    assert attempts["count"] == 2


def test_github_client_raises_after_rate_limit_retries():
    attempts = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        return httpx.Response(429, text="slow down")

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        github = GitHubClient(client=client, sleep=lambda _: None)
        with pytest.raises(GitHubError):
            github.search_repositories("topic:cli")
    assert attempts["count"] == 3
