"""Minimal GitHub REST client (standard library only)."""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request

API = "https://api.github.com"


class GitHubError(RuntimeError):
    pass


def _get(path: str) -> dict | list:
    headers = {
        "User-Agent": "ossready/0.2.0 (+https://github.com/mahirushiinaverse-coder/ossready)",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(API + path, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        raise GitHubError(f"GitHub API {exc.code} for {path}") from exc


def get_user(login: str) -> dict:
    return _get(f"/users/{urllib.parse.quote(login)}")  # type: ignore[return-value]


def get_repos(login: str) -> list[dict]:
    repos: list[dict] = []
    page = 1
    while True:
        batch = _get(f"/users/{urllib.parse.quote(login)}/repos"
                     f"?per_page=100&page={page}&sort=pushed")
        if not batch:
            return repos
        repos.extend(batch)  # type: ignore[arg-type]
        if len(batch) < 100:  # type: ignore[arg-type]
            return repos
        page += 1


def merged_external_prs(login: str) -> int:
    query = urllib.parse.quote(
        f"author:{login} type:pr is:merged -user:{login}")
    result = _get(f"/search/issues?q={query}&per_page=1")
    return int(result.get("total_count", 0))  # type: ignore[union-attr]


def external_contributors(owner: str, repos: list[dict],
                          limit: int = 10) -> dict[str, int]:
    """External contributor counts for the most-starred own repos."""
    own = sorted((r for r in repos if not r.get("fork")),
                 key=lambda r: r.get("stargazers_count", 0),
                 reverse=True)[:limit]
    counts: dict[str, int] = {}
    for repo in own:
        try:
            people = _get(f"/repos/{owner}/{repo['name']}/contributors"
                          "?per_page=100&anon=false")
        except GitHubError:
            continue
        counts[repo["name"]] = sum(
            1 for p in people  # type: ignore[union-attr]
            if p.get("login") and p["login"].lower() != owner.lower()
            and p.get("type") == "User")
    return counts


def get_repo(owner: str, name: str) -> dict:
    return _get(f"/repos/{urllib.parse.quote(owner)}"
                f"/{urllib.parse.quote(name)}")  # type: ignore[return-value]


def get_releases(owner: str, name: str, limit: int = 30) -> list[dict]:
    result = _get(f"/repos/{urllib.parse.quote(owner)}"
                  f"/{urllib.parse.quote(name)}/releases"
                  f"?per_page={limit}")
    return result  # type: ignore[return-value]


def repo_external_contributors(owner: str, name: str) -> int:
    people = _get(f"/repos/{urllib.parse.quote(owner)}"
                  f"/{urllib.parse.quote(name)}/contributors"
                  "?per_page=100&anon=false")
    return sum(1 for p in people  # type: ignore[union-attr]
               if p.get("login") and p["login"].lower() != owner.lower()
               and p.get("type") == "User")
