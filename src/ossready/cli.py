"""Command-line entry point.

    ossready <github-login>          audit an account
    ossready repo <owner/name>       audit one repository
"""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__, github
from .audit import audit_repo, audit_user
from .report import render_markdown, render_text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ossready",
        description="Audit a GitHub account or repository against the "
                    "public criteria of open-source maintainer programs "
                    "(account age, recent activity, OSI licence, "
                    "maintainer tracks), with a 0-100 readiness score.")
    parser.add_argument("target",
                        help="GitHub username, or 'repo' followed by "
                             "owner/name")
    parser.add_argument("repo", nargs="?",
                        help="owner/name when target is 'repo'")
    parser.add_argument("--json", action="store_true",
                        help="print machine-readable JSON")
    parser.add_argument("--markdown", action="store_true",
                        help="print a Markdown report")
    parser.add_argument("--lang", choices=("en", "hi", "hinglish"),
                     default="en",
                     help="report output language for text/Markdown "
                          "(default: en; JSON stays English)")
    parser.add_argument("--version", action="version",
                        version=f"ossready {__version__}")
    args = parser.parse_args(argv)

    try:
        if args.target == "repo":
            if not args.repo or "/" not in args.repo:
                parser.error("repo audit needs owner/name, "
                             "e.g. ossready repo octo/tool")
            owner, name = args.repo.split("/", 1)
            audit = audit_repo(
                github.get_repo(owner, name),
                releases=github.get_releases(owner, name),
                external_contributors=github.repo_external_contributors(
                    owner, name))
        else:
            if args.repo:
                parser.error("unexpected extra argument; for a "
                             "repository use: ossready repo owner/name")
            login = args.target
            repos = github.get_repos(login)
            audit = audit_user(
                github.get_user(login), repos,
                merged_external_prs=github.merged_external_prs(login),
                external_contributors=github.external_contributors(
                    login, repos))
    except github.GitHubError as exc:
        print(f"ossready: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(audit.to_dict(), indent=2))
    elif args.markdown:
        print(render_markdown(audit, lang=args.lang))
    else:
        print(render_text(audit, lang=args.lang))
    return 0 if audit.ready else 1


if __name__ == "__main__":
    raise SystemExit(main())
