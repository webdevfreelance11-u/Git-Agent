from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Callable

import httpx


class GitHubError(RuntimeError):
    pass


class GitHubClient:
    def __init__(
        self,
        token: str = "",
        client: httpx.Client | None = None,
        retries: int = 3,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._client = client or httpx.Client(timeout=30.0, follow_redirects=True)
        self._owns_client = client is None
        self.retries = max(1, retries)
        self.sleep = sleep
        self._client.headers.update(
            {
                "Accept": "application/vnd.github+json",
                "User-Agent": "repo-knowledge-agent/1.0",
                "X-GitHub-Api-Version": "2022-11-28",
            }
        )
        if token:
            self._client.headers["Authorization"] = f"Bearer {token}"

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "GitHubClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def _wait_for_rate_limit(self, response: httpx.Response, attempt: int) -> None:
        header_remaining = response.headers.get("x-ratelimit-remaining")
        retry_after = response.headers.get("retry-after", "")
        wait = 0.0
        if header_remaining == "0":
            reset = int(response.headers.get("x-ratelimit-reset", "0") or 0)
            wait = max(0.0, reset - datetime.now(timezone.utc).timestamp())
        if retry_after.isdigit():
            wait = max(wait, float(retry_after))
        wait = min(max(wait, 2.0 * (2**attempt)), 120.0)
        self.sleep(wait)

    def _request(self, method: str, path: str, allow_404: bool = False, **kwargs: Any) -> httpx.Response:
        url = f"https://api.github.com{path}"
        for attempt in range(self.retries):
            response = self._client.request(method, url, **kwargs)
            if allow_404 and response.status_code == 404:
                return response
            if response.status_code in (403, 429):
                if attempt + 1 < self.retries:
                    self._wait_for_rate_limit(response, attempt)
                    continue
                raise GitHubError(f"github rate limit: {response.status_code} {response.text[:160]}")
            if response.status_code >= 500:
                if attempt + 1 < self.retries:
                    self.sleep(2.0 * (2**attempt))
                    continue
                raise GitHubError(f"github returned {response.status_code}")
            if response.status_code >= 400:
                raise GitHubError(f"github returned {response.status_code}: {response.text[:160]}")
            return response
        raise GitHubError("github request failed")

    def search_repositories(self, query: str, per_page: int = 20, page: int = 1) -> list[dict[str, Any]]:
        response = self._request("GET", "/search/repositories", params={"q": query, "per_page": per_page, "page": page})
        payload = response.json()
        return list(payload.get("items", []))

    def get_repository(self, owner: str, repo: str) -> dict[str, Any]:
        return self._request("GET", f"/repos/{owner}/{repo}").json()

    def get_readme(self, owner: str, repo: str) -> str | None:
        response = self._request(
            "GET",
            f"/repos/{owner}/{repo}/readme",
            allow_404=True,
            headers={"Accept": "application/vnd.github.raw"},
        )
        if response.status_code == 404:
            return None
        return response.text

    def get_file(self, owner: str, repo: str, path: str) -> str | None:
        response = self._request(
            "GET",
            f"/repos/{owner}/{repo}/contents/{path}",
            allow_404=True,
            headers={"Accept": "application/vnd.github.raw"},
        )
        if response.status_code == 404:
            return None
        return response.text

    def get_tree(self, owner: str, repo: str) -> list[str]:
        response = self._request("GET", f"/repos/{owner}/{repo}/git/trees/HEAD")
        payload = response.json()
        return [str(item.get("path", "")) for item in payload.get("tree", []) if item.get("path")]

    def build_context(self, repo: dict[str, Any], dependency_files: list[str] | None = None) -> dict[str, Any]:
        full_name = str(repo.get("full_name", ""))
        if "/" not in full_name:
            return {"repo": repo, "readme": "", "files": {}, "tree": []}
        owner, name = full_name.split("/", 1)
        paths = dependency_files or [
            "requirements.txt", "pyproject.toml", "setup.py", "package.json",
            "go.mod", "Cargo.toml", "composer.json", "Gemfile", "Makefile",
        ]
        files: dict[str, str] = {}
        for path in paths:
            content = self.get_file(owner, name, path)
            if content:
                files[path] = content[:20000]
        try:
            tree = self.get_tree(owner, name)
        except GitHubError:
            tree = []
        return {"repo": repo, "readme": self.get_readme(owner, name) or "", "files": files, "tree": tree}
