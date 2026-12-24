# ossready

Audit a GitHub account against the public criteria of open-source
maintainer programs — account age, recent public activity, an
OSI-approved licence, and the maintainer tracks (merged external pull
requests, external contributors, dependents/downloads, OpenSSF
criticality) — and get a plain-language list of exactly which gaps to
close before you apply.

Programs like Anthropic's **Claude for Open Source** (six months of
Claude Ultra for eligible maintainers) review your public GitHub work.
Most rejections are silent, and duplicate applications are disregarded,
so checking readiness *before* applying matters. `ossready` does that
check in seconds, from public data only.

**Live checker:** https://mahirushiinaverse-coder.github.io/ossready/

## Install

```bash
pip install git+https://github.com/mahirushiinaverse-coder/ossready
```

No dependencies beyond Python 3.10+.

## Usage

```bash
ossready <github-login>              # terminal report
ossready <github-login> --markdown   # Markdown report
ossready <github-login> --json       # machine-readable
```

Exit code is `0` when the account looks ready to apply, `1` when there
are gaps, `2` on API errors — handy in CI.

Set `GITHUB_TOKEN` to raise the GitHub API rate limit.

## What it checks

General requirements (all must pass):

- GitHub account at least two years old
- Public open-source activity in the last 90 days
- At least one maintained project under an OSI-approved licence

Maintainer tracks (at least one must pass):

- 100+ pull requests merged into repos you do not own (12 months)
- 20+ unique external contributors with merged PRs on one repo
- 500+ dependent repos / 100+ dependent packages / 200,000+ monthly
  downloads / OpenSSF criticality 0.4+ — these need registry and
  dependency-graph data, so `ossready` flags them for manual
  verification instead of guessing.

## Honesty note

`ossready` only reads public data and reports it as-is. Inflating
stars, downloads, contributors, or pull requests gets applications
disqualified under maintainer-program terms — the fix for a gap is
real open-source work, and this tool tells you which work.

## Development

```bash
pip install -e .
python -m pytest
```

## Licence

MIT — see [LICENSE](LICENSE).
