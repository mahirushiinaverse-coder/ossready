from datetime import datetime, timezone

from ossready.audit import audit_user
from ossready.report import render_markdown, render_text

NOW = datetime(2026, 12, 24, tzinfo=timezone.utc)


def user(created="2020-01-01T00:00:00Z"):
    return {"login": "octocat", "created_at": created}


def repo(name="tool", license_id="MIT", pushed="2026-12-20T00:00:00Z",
         fork=False):
    return {"name": name, "fork": fork, "pushed_at": pushed,
            "license": {"spdx_id": license_id} if license_id else None}


def test_ready_maintainer():
    audit = audit_user(user(), [repo()], merged_external_prs=150,
                       external_contributors={"tool": 3}, now=NOW)
    assert audit.general_passed
    assert audit.track_passed
    assert audit.ready


def test_young_account_is_a_gap():
    audit = audit_user(user("2026-10-23T08:50:01Z"), [repo()],
                       merged_external_prs=0,
                       external_contributors={"tool": 0}, now=NOW)
    assert not audit.general_passed
    assert not audit.ready
    assert any(c.name == "general:account-age" and c.passed is False
               for c in audit.checks)


def test_unlicensed_and_stale_repos_fail_general():
    audit = audit_user(user(), [repo(license_id=None,
                                     pushed="2025-01-01T00:00:00Z")],
                       merged_external_prs=200, now=NOW)
    assert not audit.general_passed
    assert not audit.ready


def test_forks_do_not_count_as_maintained():
    audit = audit_user(user(), [repo(fork=True)],
                       merged_external_prs=0, now=NOW)
    assert not audit.general_passed


def test_community_track():
    audit = audit_user(user(), [repo()], merged_external_prs=0,
                       external_contributors={"tool": 25}, now=NOW)
    assert audit.ready


def test_reports_render():
    audit = audit_user(user(), [repo()], merged_external_prs=0, now=NOW)
    assert "ossready audit: octocat" in render_text(audit)
    assert "| general:account-age |" in render_markdown(audit)
    assert audit.to_dict()["subject"] == "octocat"
