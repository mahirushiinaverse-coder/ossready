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


@dataclass
class Audit:
    subject: str
    checks: list[Check] = field(default_factory=list)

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
        return self.general_passed and self.track_passed

    @property
    def gaps(self) -> list[Check]:
        return [c for c in self.checks if c.passed is False]

    def to_dict(self) -> dict:
        return {
            "subject": self.subject,
            "ready": self.ready,
            "general_requirements_met": self.general_passed,
            "maintainer_track_met": self.track_passed,
            "checks": [
                {"name": c.name, "passed": c.passed,
                 "detail": c.detail, "hint": c.hint}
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
        "apply once the account crosses two years."))

    recent = [r for r in own
              if (p := parse_time(r.get("pushed_at")))
              and (now - p).days <= RECENT_ACTIVITY_DAYS]
    audit.checks.append(Check(
        "general:recent-activity", bool(recent),
        f"{len(recent)} public repo(s) pushed to in the last "
        f"{RECENT_ACTIVITY_DAYS} days.",
        "Ship a release, fix an issue, or land a pull request in a "
        "public repo."))

    licensed = [r for r in own
                if ((r.get("license") or {}).get("spdx_id") in OSI_LICENSES)]
    names = ", ".join(
        f"{r['name']} ({r['license']['spdx_id']})" for r in licensed[:5])
    audit.checks.append(Check(
        "general:osi-license", bool(licensed),
        f"OSI-licensed public repos: {names or 'none'}.",
        "Add an OSI-approved licence (MIT/Apache-2.0/BSD/GPL) to a "
        "public project you maintain."))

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
            "PRs are discounted by reviewers."))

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
        "a CONTRIBUTING guide."))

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
