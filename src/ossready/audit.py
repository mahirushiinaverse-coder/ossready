"""Pure eligibility-audit logic for open-source maintainer programs.

The checks mirror the public criteria used by maintainer-support programs
(such as Anthropic's Claude for Open Source): account age, recent public
activity, an OSI-approved licence, and maintainer-track thresholds.
Everything here is a pure function over plain dicts so it can be unit
tested without any network access.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

OSI_LICENSES = {
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "GPL-2.0",
    "GPL-3.0", "LGPL-2.1", "LGPL-3.0", "MPL-2.0", "EPL-2.0",
    "AGPL-3.0", "ISC", "Unlicense", "0BSD", "Zlib", "Artistic-2.0",
}

ACCOUNT_AGE_DAYS = 730          # two years
RECENT_ACTIVITY_DAYS = 90
MERGED_EXTERNAL_PRS = 100
EXTERNAL_CONTRIBUTORS = 20
DEPENDENT_REPOS = 500
DEPENDENT_PACKAGES = 100
MONTHLY_DOWNLOADS = 200_000
OPENSSF_CRITICALITY = 0.4


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


@dataclass
class Check:
    name: str
    passed: bool | None          # None = cannot verify from public data
    detail: str
    hint: str = ""
    points: float = 0.0          # earned readiness points
    max_points: float = 0.0      # 0 = excluded from the score


@dataclass
class Audit:
    subject: str
    checks: list[Check] = field(default_factory=list)
    kind: str = "user"           # "user" or "repo"

    @property
    def score(self) -> int:
        """0-100 readiness score over the checks that could be scored.

        Unknown checks (passed=None, max_points=0) are excluded from the
        denominator instead of silently counting as zero.
        """
        scored = [c for c in self.checks if c.max_points > 0]
        total = sum(c.max_points for c in scored)
        if not total:
            return 0
        return round(100 * sum(c.points for c in scored) / total)

    @property
    def general_passed(self) -> bool:
        general = [c for c in self.checks if c.name.startswith("general:")]
        return all(c.passed for c in general)

    @property
    def track_passed(self) -> bool:
        tracks = [c for c in self.checks if c.name.startswith("track:")]
        return any(c.passed for c in tracks)

    @property
    def ready(self) -> bool:
        if self.kind == "repo":
            return self.general_passed and self.score >= 60
        return self.general_passed and self.track_passed

    @property
    def gaps(self) -> list[Check]:
        return [c for c in self.checks if c.passed is False]

    def to_dict(self) -> dict:
        return {
            "subject": self.subject,
            "kind": self.kind,
            "score": self.score,
            "ready": self.ready,
            "general_requirements_met": self.general_passed,
            "maintainer_track_met": self.track_passed,
            "checks": [
                {"name": c.name, "passed": c.passed,
                 "detail": c.detail, "hint": c.hint,
                 "points": round(c.points, 1),
                 "max_points": c.max_points}
                for c in self.checks
            ],
        }


def audit_user(user: dict, repos: list[dict],
               merged_external_prs: int | None = None,
               external_contributors: dict[str, int] | None = None,
               now: datetime | None = None) -> Audit:
    """Audit a GitHub user dict plus their public repo dicts."""
    now = now or datetime.now(timezone.utc)
    audit = Audit(subject=user.get("login", "unknown"))
    own = [r for r in repos if not r.get("fork")]

    created = parse_time(user.get("created_at"))
    age_days = (now - created).days if created else 0
    audit.checks.append(Check(
        "general:account-age", age_days >= ACCOUNT_AGE_DAYS,
        f"GitHub account is {age_days} days old "
        f"(created {user.get('created_at', 'unknown')[:10]}); "
        f"programs typically require {ACCOUNT_AGE_DAYS}+ days.",
        "Account age cannot be accelerated; keep contributing and "
        "apply once the account crosses two years.",
        points=25 * min(age_days, ACCOUNT_AGE_DAYS) / ACCOUNT_AGE_DAYS,
        max_points=25))

    recent = [r for r in own
              if (p := parse_time(r.get("pushed_at")))
              and (now - p).days <= RECENT_ACTIVITY_DAYS]
    audit.checks.append(Check(
        "general:recent-activity", bool(recent),
        f"{len(recent)} public repo(s) pushed to in the last "
        f"{RECENT_ACTIVITY_DAYS} days.",
        "Ship a release, fix an issue, or land a pull request in a "
        "public repo.",
        points=15 if recent else 0, max_points=15))

    licensed = [r for r in own
                if ((r.get("license") or {}).get("spdx_id") in OSI_LICENSES)]
    names = ", ".join(
        f"{r['name']} ({r['license']['spdx_id']})" for r in licensed[:5])
    audit.checks.append(Check(
        "general:osi-license", bool(licensed),
        f"OSI-licensed public repos: {names or 'none'}.",
        "Add an OSI-approved licence (MIT/Apache-2.0/BSD/GPL) to a "
        "public project you maintain.",
        points=20 if licensed else 0, max_points=20))

    if merged_external_prs is None:
        audit.checks.append(Check(
            "track:merged-external-prs", None,
            "Merged external PR count not fetched."))
    else:
        audit.checks.append(Check(
            "track:merged-external-prs",
            merged_external_prs >= MERGED_EXTERNAL_PRS,
            f"{merged_external_prs} merged pull requests into repos "
            f"you do not own (threshold {MERGED_EXTERNAL_PRS} in 12 months).",
            "Contribute substantive fixes upstream; trivial or automated "
            "PRs are discounted by reviewers.",
            points=20 * min(merged_external_prs, MERGED_EXTERNAL_PRS)
            / MERGED_EXTERNAL_PRS, max_points=20))

    contributors = external_contributors or {}
    best_repo, best_count = (max(contributors.items(), key=lambda kv: kv[1])
                             if contributors else ("none", 0))
    audit.checks.append(Check(
        "track:external-contributors",
        best_count >= EXTERNAL_CONTRIBUTORS if contributors else None,
        f"Most external contributors on one repo: {best_count} "
        f"({best_repo}); threshold {EXTERNAL_CONTRIBUTORS} in 12 months."
        if contributors else "Contributor counts not fetched.",
        "Grow a real community: good-first-issues, responsive reviews, "
        "a CONTRIBUTING guide.",
        points=(10 * min(best_count, EXTERNAL_CONTRIBUTORS)
                / EXTERNAL_CONTRIBUTORS) if contributors else 0,
        max_points=10 if contributors else 0))

    audit.checks.append(Check(
        "track:dependents-and-downloads", None,
        f"Dependent repos ({DEPENDENT_REPOS}+), dependent packages "
        f"({DEPENDENT_PACKAGES}+), monthly downloads "
        f"({MONTHLY_DOWNLOADS:,}+) and OpenSSF criticality "
        f"({OPENSSF_CRITICALITY}+) need registry/dependency-graph data; "
        "check your package page and GitHub's dependency graph.",
        "Publish the package to a public registry (PyPI/npm/crates.io) "
        "so downloads and dependents become measurable."))
    return audit


def audit_repo(repo: dict, releases: list[dict] | None = None,
               external_contributors: int | None = None,
               now: datetime | None = None) -> Audit:
    """Audit one repository dict (plus releases/contributors if fetched)."""
    now = now or datetime.now(timezone.utc)
    owner = (repo.get("owner") or {}).get("login", "")
    subject = repo.get("full_name") or f"{owner}/{repo.get('name', '?')}"
    audit = Audit(subject=subject, kind="repo")

    licence = (repo.get("license") or {}).get("spdx_id")
    audit.checks.append(Check(
        "general:osi-license", licence in OSI_LICENSES,
        f"Licence: {licence or 'none detected'}.",
        "Add an OSI-approved licence file (MIT/Apache-2.0/BSD/GPL) so "
        "others can legally use and contribute to the project.",
        points=25 if licence in OSI_LICENSES else 0, max_points=25))

    pushed = parse_time(repo.get("pushed_at"))
    days = (now - pushed).days if pushed else None
    archived = bool(repo.get("archived"))
    active = days is not None and days <= RECENT_ACTIVITY_DAYS and not archived
    activity_points = 0
    if days is not None and not archived:
        activity_points = (20 if days <= RECENT_ACTIVITY_DAYS
                           else 10 if days <= 365 else 0)
    audit.checks.append(Check(
        "general:recent-activity", active,
        (f"Last push {days} day(s) ago"
         + ("; repository is archived." if archived else "."))
        if days is not None else "Last push date unknown.",
        "Ship a fix, release, or documentation update; archived or "
        "long-dormant repos read as unmaintained.",
        points=activity_points, max_points=20))

    releases = releases or []
    latest = releases[0] if releases else None
    audit.checks.append(Check(
        "general:releases", bool(releases),
        f"{len(releases)} release(s) fetched"
        + (f"; latest {latest.get('tag_name', '?')} "
           f"({(latest.get('published_at') or '')[:10]})."
           if latest else "; none found."),
        "Tag a release with notes so users and reviewers can see the "
        "project ships versioned software.",
        points=min(len(releases), 3) / 3 * 15, max_points=15))

    if external_contributors is None:
        audit.checks.append(Check(
            "track:external-contributors", None,
            "External contributor count not fetched."))
    else:
        audit.checks.append(Check(
            "track:external-contributors",
            external_contributors >= EXTERNAL_CONTRIBUTORS,
            f"{external_contributors} external contributor(s); "
            f"community threshold is {EXTERNAL_CONTRIBUTORS} with merged "
            "pull requests in 12 months.",
            "Add good-first-issues and a CONTRIBUTING guide, and review "
            "outside pull requests promptly.",
            points=15 * min(external_contributors, EXTERNAL_CONTRIBUTORS)
            / EXTERNAL_CONTRIBUTORS, max_points=15))

    stars = repo.get("stargazers_count", 0) or 0
    forks = repo.get("forks_count", 0) or 0
    audit.checks.append(Check(
        "track:adoption", stars >= 100,
        f"{stars} star(s), {forks} fork(s).",
        "Adoption follows usefulness: clear README, examples, and a "
        "live demo beat promotion.",
        points=15 * min(stars, 100) / 100, max_points=15))

    issues = repo.get("open_issues_count", 0) or 0
    audit.checks.append(Check(
        "health:open-issues", issues < 100,
        f"{issues} open issue(s) (includes open pull requests).",
        "Triage the backlog: label, close stale reports, and answer "
        "questions so the queue signals active maintenance.",
        points=10 if issues < 100 else 0, max_points=10))
    return audit
