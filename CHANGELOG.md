# Changelog

## 0.2.0
- Repository audit: `ossready repo owner/name` (licence, activity,
  releases, external contributors, adoption, open-issue health).
- 0-100 readiness score with per-check points in text, Markdown, JSON.
- MCP stdio server `ossready-mcp` with `audit_github_user` and
  `audit_github_repo` tools for Codex / Claude Code.
- Reusable composite GitHub Action (`action.yml`) writing the report
  to the step summary, with `score`/`ready` outputs.
- Dynamic web dashboard: live GitHub API, score ring, sortable repo
  table, shareable `?user=` / `?repo=` links, Markdown export,
  loading/error/rate-limit states.

## 0.1.0
- First release: account-age, recent-activity, OSI-licence,
  merged-external-PR and external-contributor checks, with terminal,
  Markdown and JSON reports, plus a live web checker.
