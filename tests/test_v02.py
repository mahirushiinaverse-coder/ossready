"""v0.2.0: repo audit, scoring, MCP protocol, CLI routing."""
import json
from datetime import datetime, timezone

from ossready.audit import audit_repo, audit_user
from ossready.mcp import handle_request
from ossready.report import render_markdown, render_text

NOW = datetime(2026, 12, 25, tzinfo=timezone.utc)


def repo_dict(**over):
    base = {
        "full_name": "octo/tool", "name": "tool",
        "owner": {"login": "octo"}, "fork": False, "archived": False,
        "license": {"spdx_id": "MIT"},
        "pushed_at": "2026-12-20T00:00:00Z",
        "created_at": "2024-01-01T00:00:00Z",
        "stargazers_count": 250, "forks_count": 40,
        "open_issues_count": 5, "description": "A tool",
        "homepage": "https://example.com", "topics": ["cli"],
    }
    base.update(over)
    return base


def test_repo_audit_healthy():
    audit = audit_repo(repo_dict(), releases=[
        {"tag_name": "v1.0.0", "published_at": "2026-12-01T00:00:00Z"},
        {"tag_name": "v0.9.0", "published_at": "2026-10-01T00:00:00Z"},
        {"tag_name": "v0.8.0", "published_at": "2026-08-01T00:00:00Z"},
    ], external_contributors=25, now=NOW)
    assert audit.subject == "octo/tool"
    assert audit.kind == "repo"
    assert audit.ready
    assert audit.score >= 90
    detail = " ".join(c.detail for c in audit.checks)
    assert "v1.0.0" in detail and "250" in detail


def test_repo_audit_gaps():
    audit = audit_repo(repo_dict(
        license=None, pushed_at="2024-01-01T00:00:00Z",
        stargazers_count=0, forks_count=0, open_issues_count=300,
        archived=True), releases=[], external_contributors=0, now=NOW)
    assert not audit.ready
    assert audit.score < 40
    assert audit.gaps


def test_user_score_breakdown():
    audit = audit_user(
        {"login": "octocat", "created_at": "2020-01-01T00:00:00Z"},
        [{"name": "tool", "fork": False,
          "pushed_at": "2026-12-20T00:00:00Z",
          "license": {"spdx_id": "MIT"}}],
        merged_external_prs=50,
        external_contributors={"tool": 10}, now=NOW)
    assert 0 <= audit.score <= 100
    data = audit.to_dict()
    assert data["score"] == audit.score
    assert data["kind"] == "user"
    scored = [c for c in data["checks"] if c["max_points"]]
    assert scored and all("points" in c for c in scored)
    assert "Score:" in render_text(audit)
    assert "Score" in render_markdown(audit)


def test_young_account_scores_lower_than_old():
    repos = [{"name": "tool", "fork": False,
              "pushed_at": "2026-12-20T00:00:00Z",
              "license": {"spdx_id": "MIT"}}]
    young = audit_user({"login": "a",
                        "created_at": "2026-10-23T00:00:00Z"}, repos,
                       merged_external_prs=0,
                       external_contributors={"tool": 0}, now=NOW)
    old = audit_user({"login": "b",
                      "created_at": "2020-01-01T00:00:00Z"}, repos,
                     merged_external_prs=0,
                     external_contributors={"tool": 0}, now=NOW)
    assert young.score < old.score


FAKE = {
    "audit_user": lambda login: {"subject": login, "score": 42},
    "audit_repo": lambda owner, name: {"subject": f"{owner}/{name}",
                                       "score": 77},
}


def rpc(method, params=None, id=1):
    return handle_request({"jsonrpc": "2.0", "id": id, "method": method,
                           "params": params or {}}, fetchers=FAKE)


def test_mcp_initialize_and_tools_list():
    init = rpc("initialize", {"protocolVersion": "2024-11-05"})
    assert init["result"]["serverInfo"]["name"] == "ossready"
    assert init["result"]["protocolVersion"] == "2024-11-05"
    tools = rpc("tools/list")["result"]["tools"]
    names = {t["name"] for t in tools}
    assert names == {"audit_github_user", "audit_github_repo"}
    for tool in tools:
        assert tool["inputSchema"]["type"] == "object"


def test_mcp_tools_call():
    out = rpc("tools/call", {"name": "audit_github_user",
                             "arguments": {"login": "octocat"}})
    payload = json.loads(out["result"]["content"][0]["text"])
    assert payload == {"subject": "octocat", "score": 42}
    out = rpc("tools/call", {"name": "audit_github_repo",
                             "arguments": {"owner": "octo",
                                           "name": "tool"}})
    assert json.loads(out["result"]["content"][0]["text"])["score"] == 77


def test_mcp_errors_and_notification():
    assert rpc("nope")["error"]["code"] == -32601
    bad = rpc("tools/call", {"name": "audit_github_user",
                             "arguments": {}})
    assert bad["error"]["code"] == -32602
    note = handle_request({"jsonrpc": "2.0",
                           "method": "notifications/initialized"},
                          fetchers=FAKE)
    assert note is None


def test_cli_repo_routing(monkeypatch, capsys):
    from ossready import cli, github
    monkeypatch.setattr(github, "get_repo",
                        lambda owner, name: repo_dict())
    monkeypatch.setattr(github, "get_releases",
                        lambda owner, name: [{"tag_name": "v1.0.0",
                                              "published_at":
                                              "2026-12-01T00:00:00Z"}])
    monkeypatch.setattr(github, "repo_external_contributors",
                        lambda owner, name: 3)
    code = cli.main(["repo", "octo/tool", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert data["subject"] == "octo/tool"
    assert data["kind"] == "repo"
    assert code in (0, 1)
