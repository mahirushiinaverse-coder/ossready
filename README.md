# ossready

Audit a GitHub account against the public criteria of open-source
maintainer programs — account age, recent public activity, an
OSI-approved licence, and the maintainer tracks (merged external pull
requests, external contributors, dependents/downloads, OpenSSF
criticality) — and get a plain-language list of exactly which gaps to
close before you apply.

Programs like Anthropic's **Claude for Open Source** and OpenAI's
**Codex for Open Source** review your public GitHub work.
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
ossready <github-login>              # audit an account
ossready repo <owner/name>           # audit one repository
ossready <github-login> --markdown   # Markdown report
ossready repo <owner/name> --json    # machine-readable
```

Every report carries a **0-100 readiness score** with a per-check
points breakdown, in terminal, Markdown, and JSON output. Checks that
cannot be verified from public data are excluded from the score rather
than silently counted as zero.

The [live dashboard](https://mahirushiinaverse-coder.github.io/ossready/)
does the same audit in your browser — shareable links like
`?user=<login>` and `?repo=<owner/name>`, a sortable repository table,
and a Markdown report download.

## Use it from an AI assistant (MCP)

`ossready-mcp` is a Model Context Protocol stdio server (no extra
dependencies) exposing `audit_github_user` and `audit_github_repo`
tools, so Codex or Claude Code can audit accounts and repositories
mid-conversation.

Codex (`~/.codex/config.toml`):

```toml
[mcp_servers.ossready]
command = "ossready-mcp"
```

Claude Code (`.mcp.json` in your project, or `claude mcp add`):

```json
{
  "mcpServers": {
    "ossready": { "command": "ossready-mcp" }
  }
}
```

## Use it in CI (GitHub Action)

```yaml
- uses: mahirushiinaverse-coder/ossready@v0.2.0
  with:
    target: ${{ github.repository_owner }}   # or owner/name with kind: repo
    kind: user                               # user | repo
    # fail-on-gap: "true"                    # optional: fail when not ready
```

The Markdown report lands in the job's step summary; `score` and
`ready` are exposed as step outputs.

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

Repository audits check licence, recent activity, releases, external
contributors, adoption (stars/forks), and open-issue health.

## Limitations

- Dependents, registry downloads, and OpenSSF criticality are flagged
  for manual verification — GitHub's public API does not expose them.
- Contributor counts cover the first 100 contributors per repository.
- Unauthenticated GitHub API use is rate-limited (60 requests/hour per
  IP); set `GITHUB_TOKEN` for the higher limit. The dashboard runs
  unauthenticated in your browser and says so when limited.
- A high score is not a guarantee: programs review substance, and
  trivial or automated activity is discounted.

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
