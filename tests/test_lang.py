from __future__ import annotations

import pytest

from ossready.audit import Audit, Check
from ossready.cli import main
from ossready.report import render_markdown, render_text


def _sample_audit() -> Audit:
    return Audit(
        subject="octocat",
        kind="user",
        checks=[
            Check(
                name="Account age",
                passed=True,
                points=15,
                max_points=15,
                detail="3.0 years old",
            ),
            Check(
                name="External contributors",
                passed=False,
                points=0,
                max_points=25,
                detail="2 external contributors",
                hint="Welcome more external PRs",
            ),
            Check(
                name="OpenSSF criticality",
                passed=None,
                points=0,
                max_points=0,
                detail="Cannot be verified from public API",
            ),
        ],
    )


def test_render_text_hindi():
    out = render_text(_sample_audit(), lang="hi")
    assert "स्कोर" in out
    assert "सत्यापित करें" in out or "अज्ञात" in out or "??" in out


def test_render_text_hinglish():
    out = render_text(_sample_audit(), lang="hinglish")
    assert "Score" in out or "score" in out.lower()
    assert "ready" in out.lower() or "Taiyaar" in out or "taiyaar" in out
    assert "Manual check" in out or "verify" in out or "??" in out


def test_render_markdown_hindi():
    out = render_markdown(_sample_audit(), lang="hi")
    assert "स्कोर" in out
    assert "❓" in out


def test_render_markdown_hinglish():
    out = render_markdown(_sample_audit(), lang="hinglish")
    assert "| Check |" in out or "| जाँच |" in out
    assert "❓" in out


def test_cli_lang_flag_rejects_invalid_value(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["octocat", "--lang", "fr"])
    assert exc.value.code == 2