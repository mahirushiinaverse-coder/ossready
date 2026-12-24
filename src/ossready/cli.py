"""Command-line entry point: `ossready <github-login>`."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__, github
from .audit import audit_user
from .report import render_markdown, render_text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ossready",
        description="Audit a GitHub account against the public criteria "
                    "of open-source maintainer programs (account age, "
                    "recent activity, OSI licence, maintainer tracks).")
    parser.add_argument("login", help="GitHub username to audit")
    parser.add_argument("--json", action="store_true",
                        help="print machine-readable JSON")
    parser.add_argument("--markdown", action="store_true",
                        help="print a Markdown report")
    parser.add_argument("--version", action="version",
                        version=f"ossready {__version__}")
    args = parser.parse_args(argv)

    try:
        user = github.get_user(args.login)
        repos = github.get_repos(args.login)
        prs = github.merged_external_prs(args.login)
        contributors = github.external_contributors(args.login, repos)
    except github.GitHubError as exc:
        print(f"ossready: {exc}", file=sys.stderr)
        return 2

    audit = audit_user(user, repos, merged_external_prs=prs,
                       external_contributors=contributors)
    if args.json:
        print(json.dumps(audit.to_dict(), indent=2))
    elif args.markdown:
        print(render_markdown(audit))
    else:
        print(render_text(audit))
    return 0 if audit.ready else 1


if __name__ == "__main__":
    raise SystemExit(main())
