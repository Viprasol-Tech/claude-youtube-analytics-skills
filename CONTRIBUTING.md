# Contributing

Thanks for helping creators read their numbers honestly. Fixes, new skills, better checklists and corrections
are all welcome.

## Ways to help

- **Fix a fact.** Link the YouTube Help page, API reference or changelog entry for every fact.
- **Send an export format we do not read.** Open an issue with the header line and one made-up row, never real channel data.
- **Improve a skill.** Each skill is a folder in `plugins/youtube-analyst/skills/`
  with a `SKILL.md` (YAML frontmatter `name` + `description`, then instructions).
- **Improve the scripts.** They must stay standard-library only, make no network calls, and keep `--self-test` passing.

## Before you open a PR

```bash
python tests/validate_repo.py
python plugins/youtube-analyst/skills/youtube-channel-report/scripts/yt_studio.py --self-test
python plugins/youtube-analyst/skills/youtube-retention/scripts/yt_retention.py --self-test
python plugins/youtube-analyst/skills/youtube-metadata-check/scripts/yt_meta_check.py --self-test
```

## Ground rules

- Accuracy over volume: cite primary sources.
- No scraping or downloading features: YouTube's terms forbid them.
- Say "consistent with", not "caused by": an export cannot prove why viewers behaved as they did.
