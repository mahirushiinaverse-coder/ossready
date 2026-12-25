"""Render an Audit as terminal text or Markdown."""

from __future__ import annotations

from .audit import Audit

_VALID_LANGS = ("en", "hi", "hinglish")

TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        "audit_title": "ossready audit",
        "score": "Score",
        "pts": "pts",
        "mark_pass": "PASS",
        "mark_gap": "GAP ",
        "mark_unknown": "??  ",
        "md_col_check": "Check",
        "md_col_result": "Result",
        "md_col_points": "Points",
        "md_col_detail": "Detail",
        "md_pass": "✅ pass",
        "md_gap": "❌ gap",
        "md_unknown": "❓ verify manually",
        "general_req": "General requirements",
        "maintainer_track": "Maintainer track",
        "ready_to_apply": "Ready to apply",
        "met": "met",
        "not_met_text": "NOT met",
        "not_met_md": "not met",
        "ready_yes_text": "YES",
        "ready_yes_md": "yes",
        "ready_no": "not yet",
        "gaps_heading": "How to close the gaps",
    },
    "hi": {
        "audit_title": "ossready ऑडिट",
        "score": "स्कोर",
        "pts": "अंक",
        "mark_pass": "PASS",
        "mark_gap": "GAP ",
        "mark_unknown": "??  ",
        "md_col_check": "जाँच",
        "md_col_result": "परिणाम",
        "md_col_points": "अंक",
        "md_col_detail": "विवरण",
        "md_pass": "✅ सफल",
        "md_gap": "❌ कमी",
        "md_unknown": "❓ मैन्युअल रूप से सत्यापित करें",
        "general_req": "सामान्य आवश्यकताएँ",
        "maintainer_track": "मेंटेनर ट्रैक",
        "ready_to_apply": "आवेदन के लिए तैयार",
        "met": "पूरी",
        "not_met_text": "पूरी नहीं",
        "not_met_md": "पूरी नहीं",
        "ready_yes_text": "हाँ",
        "ready_yes_md": "हाँ",
        "ready_no": "अभी नहीं",
        "gaps_heading": "कमियाँ कैसे दूर करें",
    },
    "hinglish": {
        "audit_title": "ossready audit",
        "score": "Score",
        "pts": "pts",
        "mark_pass": "PASS",
        "mark_gap": "GAP ",
        "mark_unknown": "??  ",
        "md_col_check": "Check",
        "md_col_result": "Result",
        "md_col_points": "Points",
        "md_col_detail": "Detail",
        "md_pass": "✅ pass",
        "md_gap": "❌ gap",
        "md_unknown": "❓ manual verify karo",
        "general_req": "General requirements",
        "maintainer_track": "Maintainer track",
        "ready_to_apply": "Apply karne ke liye ready",
        "met": "complete",
        "not_met_text": "complete nahi",
        "not_met_md": "complete nahi",
        "ready_yes_text": "HAAN",
        "ready_yes_md": "haan",
        "ready_no": "abhi nahi",
        "gaps_heading": "Gaps kaise close karein",
    },
}


def _strings(lang: str) -> dict[str, str]:
    if lang not in TRANSLATIONS:
        raise ValueError(
            f"Unsupported lang {lang!r}; expected one of {_VALID_LANGS}"
        )
    return TRANSLATIONS[lang]


def _mark(passed: bool | None, lang: str = "en") -> str:
    t = _strings(lang)
    return {
        True: t["mark_pass"],
        False: t["mark_gap"],
        None: t["mark_unknown"],
    }[passed]


def render_text(audit: Audit, lang: str = "en") -> str:
    t = _strings(lang)
    lines = [
        f"{t['audit_title']}: {audit.subject} ({audit.kind})",
        f"{t['score']}: {audit.score}/100",
        "",
    ]
    for check in audit.checks:
        pts = (
            f" ({check.points:.0f}/{check.max_points:.0f} {t['pts']})"
            if check.max_points
            else ""
        )
        lines.append(f"[{_mark(check.passed, lang)}] {check.name}{pts}")
        lines.append(f"       {check.detail}")
        if check.passed is False and check.hint:
            lines.append(f"       -> {check.hint}")
    general_val = t["met"] if audit.general_passed else t["not_met_text"]
    track_val = t["met"] if audit.track_passed else t["not_met_text"]
    ready_val = t["ready_yes_text"] if audit.ready else t["ready_no"]
    lines += [
        "",
        f"{t['general_req']}: {general_val}",
        f"{t['maintainer_track']}:     {track_val}",
        f"{t['ready_to_apply']}:       {ready_val}",
    ]
    return "\n".join(lines)


def render_markdown(audit: Audit, lang: str = "en") -> str:
    t = _strings(lang)
    lines = [
        f"# {t['audit_title']}: {audit.subject} ({audit.kind})",
        "",
        f"**{t['score']}: {audit.score}/100**",
        "",
        f"| {t['md_col_check']} | {t['md_col_result']} | {t['md_col_points']} | {t['md_col_detail']} |",
        "|---|---|---|---|",
    ]
    for check in audit.checks:
        result = {
            True: t["md_pass"],
            False: t["md_gap"],
            None: t["md_unknown"],
        }[check.passed]
        pts = (
            f"{check.points:.0f}/{check.max_points:.0f}"
            if check.max_points
            else "—"
        )
        lines.append(f"| {check.name} | {result} | {pts} | {check.detail} |")
    general_val = t["met"] if audit.general_passed else t["not_met_md"]
    track_val = t["met"] if audit.track_passed else t["not_met_md"]
    ready_val = t["ready_yes_md"] if audit.ready else t["ready_no"]
    lines += [
        "",
        f"- {t['general_req']}: **{general_val}**",
        f"- {t['maintainer_track']}: **{track_val}**",
        f"- {t['ready_to_apply']}: **{ready_val}**",
    ]
    gaps = [c for c in audit.gaps if c.hint]
    if gaps:
        lines += ["", f"## {t['gaps_heading']}", ""]
        lines += [f"- **{c.name}** — {c.hint}" for c in gaps]
    return "\n".join(lines) + "\n"