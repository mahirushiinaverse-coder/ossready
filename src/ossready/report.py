"""Render an Audit as terminal text or Markdown."""

from __future__ import annotations

from .audit import Audit


def _mark(passed: bool | None) -> str:
    return {True: "PASS", False: "GAP ", None: "??  "}[passed]


def render_text(audit: Audit) -> str:
    lines = [f"ossready audit: {audit.subject} ({audit.kind})",
             f"Score: {audit.score}/100", ""]
    for check in audit.checks:
        pts = (f" ({check.points:.0f}/{check.max_points:.0f} pts)"
               if check.max_points else "")
        lines.append(f"[{_mark(check.passed)}] {check.name}{pts}")
        lines.append(f"       {check.detail}")
        if check.passed is False and check.hint:
            lines.append(f"       -> {check.hint}")
    lines += ["",
              f"General requirements: {'met' if audit.general_passed else 'NOT met'}",
              f"Maintainer track:     {'met' if audit.track_passed else 'NOT met'}",
              f"Ready to apply:       {'YES' if audit.ready else 'not yet'}"]
    return "\n".join(lines)


def render_markdown(audit: Audit) -> str:
    lines = [f"# ossready audit: {audit.subject} ({audit.kind})", "",
             f"**Score: {audit.score}/100**", "",
             "| Check | Result | Points | Detail |", "|---|---|---|---|"]
    for check in audit.checks:
        result = {True: "✅ pass", False: "❌ gap",
                  None: "❓ verify manually"}[check.passed]
        pts = (f"{check.points:.0f}/{check.max_points:.0f}"
               if check.max_points else "—")
        lines.append(f"| {check.name} | {result} | {pts} | {check.detail} |")
    lines += ["",
              f"- General requirements: **{'met' if audit.general_passed else 'not met'}**",
              f"- Maintainer track: **{'met' if audit.track_passed else 'not met'}**",
              f"- Ready to apply: **{'yes' if audit.ready else 'not yet'}**"]
    gaps = [c for c in audit.gaps if c.hint]
    if gaps:
        lines += ["", "## How to close the gaps", ""]
        lines += [f"- **{c.name}** — {c.hint}" for c in gaps]
    return "\n".join(lines) + "\n"
