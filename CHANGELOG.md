# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.1] - 2026-12-16

### Added
- A README inside the plugin folder: what it runs, reads and sends, example requests and help.

## [1.0.0] - 2026-12-16

### Added
- `youtube-analyst` Claude Code plugin with 6 skills: `youtube-channel-report`, `youtube-ctr-tests`,
  `youtube-retention`, `youtube-metadata-check`, `youtube-policy-check`, `youtube-data-api`.
- `yt_studio.py`: channel report, CTR comparison, traffic-mix split and sample sizes from Studio exports.
- `yt_retention.py`: retention curves (Studio CSV or API JSON) to timestamps and captions.
- `yt_meta_check.py`: title, description, chapters, hashtags and tags against the documented limits.
