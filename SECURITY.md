# Security policy

## Reporting a vulnerability

Please report security problems privately through
[GitHub security advisories](https://github.com/Viprasol-Tech/claude-youtube-analytics-skills/security/advisories/new)
or by email to [support@viprasol.com](mailto:support@viprasol.com). Do not open a public issue.
We aim to reply within 3 working days.

## Scope

- The bundled scripts (`yt_studio.py`, `yt_retention.py`, `yt_meta_check.py`) read files you pass in, make no
  network calls and never change anything on YouTube.
- Skill instructions that could lead an assistant to publish, change or delete videos without the
  user's say-so, or to expose OAuth tokens.

## Keep channel data private

Exports contain unpublished numbers about your channel. Never attach a real export, an API key or an
OAuth token to a public issue or pull request.
