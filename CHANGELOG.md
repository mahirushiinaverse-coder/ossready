# Changelog

## 0.2.2
- Hindi/Hinglish reports: `--lang {en,hi,hinglish}` for CLI text and
  Markdown output (JSON stays English), first external contribution
  by @paulbipasa796-dot (PR #4).
- Dashboard EN / हिंदी / Hinglish toggle re-rendering the audit
  report in place, persisted in the share URL as `&lang=`.

## 0.2.1
- Dashboard redesign (Velmora Volt Canvas direction): bold graphic
  identity, original check-mark logo/favicon, semantic sections
  (how it works, what is checked, three ways to run it, FAQ),
  entrance motion with reduced-motion support, no-JS fallback text.
- Perfect responsive layout verified at 1440/1024/768/390/320px:
  no horizontal overflow, 44px+ touch targets, swipeable repo table
  with a visible hint on mobile.
- Forgiving input: full github.com URLs, @username and trailing
  slashes accepted; on a 404, dot/underscore variants are tried
  automatically (e.g. psyche.silent resolves to psyche-silent with
  a "Showing X (you typed Y)" note); clear error with a valid
  username example when nothing matches.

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
