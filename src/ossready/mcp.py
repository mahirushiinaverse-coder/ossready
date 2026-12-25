"""MCP stdio server for ossready (standard library only).

Speaks newline-delimited JSON-RPC 2.0 as used by the Model Context
Protocol stdio transport: `initialize`, `tools/list`, `tools/call`,
`ping`. Tools return the same JSON audit as `ossready --json`.
"""

from __future__ import annotations

import json
import sys
from typing import Callable

from . import __version__, github
from .audit import audit_repo, audit_user

TOOLS = [
    {
        "name": "audit_github_user",
        "description": "Audit a GitHub account against open-source "
                       "maintainer-program criteria (account age, "
                       "recent activity, OSI licence, merged external "
                       "PRs, contributors) with a 0-100 readiness score.",
        "inputSchema": {
            "type": "object",
            "properties": {"login": {"type": "string",
                                     "description": "GitHub username"}},
            "required": ["login"],
        },
    },
    {
        "name": "audit_github_repo",
        "description": "Audit one GitHub repository (licence, activity, "
                       "releases, external contributors, adoption, "
                       "open issues) with a 0-100 readiness score.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "name": {"type": "string"},
            },
            "required": ["owner", "name"],
        },
    },
]


def _real_audit_user(login: str) -> dict:
    user = github.get_user(login)
    repos = github.get_repos(login)
    return audit_user(
        user, repos,
        merged_external_prs=github.merged_external_prs(login),
        external_contributors=github.external_contributors(login, repos),
    ).to_dict()


def _real_audit_repo(owner: str, name: str) -> dict:
    return audit_repo(
        github.get_repo(owner, name),
        releases=github.get_releases(owner, name),
        external_contributors=github.repo_external_contributors(owner, name),
    ).to_dict()


DEFAULT_FETCHERS: dict[str, Callable] = {
    "audit_user": _real_audit_user,
    "audit_repo": _real_audit_repo,
}


def _error(req_id, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": req_id,
            "error": {"code": code, "message": message}}


def handle_request(request: dict,
                   fetchers: dict[str, Callable] | None = None) -> dict | None:
    """Handle one JSON-RPC request; None means notification (no reply)."""
    fetchers = fetchers or DEFAULT_FETCHERS
    method = request.get("method", "")
    req_id = request.get("id")
    params = request.get("params") or {}

    if req_id is None:                       # notification
        return None
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": req_id, "result": {
            "protocolVersion": params.get("protocolVersion",
                                          "2024-11-05"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "ossready", "version": __version__},
        }}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id,
                "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "audit_github_user":
                if not args.get("login"):
                    return _error(req_id, -32602, "login is required")
                payload = fetchers["audit_user"](args["login"])
            elif name == "audit_github_repo":
                if not args.get("owner") or not args.get("name"):
                    return _error(req_id, -32602,
                                  "owner and name are required")
                payload = fetchers["audit_repo"](args["owner"],
                                                 args["name"])
            else:
                return _error(req_id, -32602, f"unknown tool: {name}")
        except github.GitHubError as exc:
            return {"jsonrpc": "2.0", "id": req_id, "result": {
                "content": [{"type": "text", "text": str(exc)}],
                "isError": True}}
        return {"jsonrpc": "2.0", "id": req_id, "result": {
            "content": [{"type": "text",
                         "text": json.dumps(payload, indent=2)}],
            "isError": False}}
    return _error(req_id, -32601, f"method not found: {method}")


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = handle_request(request)
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
