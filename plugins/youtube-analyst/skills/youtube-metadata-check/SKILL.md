---
name: youtube-metadata-check
description: Check a YouTube title, description, chapters, hashtags and tags against the documented limits before upload - 100-character title, 5,000-character description, how the 500 tag characters are really counted, tags YouTube drops silently, chapters that will not appear (first at 00:00, at least three, rising, 10 seconds each), the 60-hashtag rule, forbidden characters - plus thumbnail, end screen, card, caption and Shorts limits as of December 2026. Use when someone writes or reviews YouTube metadata, asks why chapters or hashtags do not show, what size a thumbnail must be, how many tags or hashtags to use, or gets invalidTitle, invalidTags or invalidDescription from the API.
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/scripts/yt_meta_check.py *)
---

# YouTube metadata check

Facts checked 16 December 2026; sources in [reference.md](reference.md). Many guides
still quote old limits (2 MB thumbnails, 15 hashtags).

## Run it

```bash
python ${CLAUDE_SKILL_DIR}/scripts/yt_meta_check.py --title "How I grew ten basil plants" --description description.txt --tags "basil, herb garden" --duration 8:32
python ${CLAUDE_SKILL_DIR}/scripts/yt_meta_check.py --json video.json
```

`--json` takes a Data API video resource. Exit code 1 means YouTube would reject
something or a feature would not work.

## Limits

| Item | Rule |
|---|---|
| Title | 1 to 100 characters, no `<` or `>` |
| Description | 5,000 characters, no `<` or `>`; clickable links need Advanced features |
| Chapters | timestamp first on each line, first at 00:00, at least 3, rising, each 10 s or longer; a `Correction:` block goes after them; need Advanced features, and none during an active strike |
| Hashtags | more than **60** and all are ignored; up to 3 are shown by the title, chosen by YouTube |
| Tags | 500 characters in total, commas counted, +2 for each tag with a space; over 100 characters, single letters and duplicates vanish without an error |
| Thumbnail | 3840x2160 recommended, at least 640 px wide, JPG or PNG, up to 50 MB; Shorts 2160x3840 |
| End screen | last 5 to 20 s, video of 25 s or more, up to 4 elements |
| Cards | up to 5 |
| Captions | `.srt`, `.sbv`, `.vtt` and others; SRT in plain UTF-8 |
| Short | square or vertical, up to 3 minutes. Over 1 minute with **any** active copyright claim it is blocked worldwide |
| Length | 15 minutes until the phone number is verified, then 12 hours or 256 GB |

How much of a title is visible depends on the device, and YouTube publishes no number.
Put the important words first instead of quoting a "safe" length.

## What matters and what does not

- YouTube's search uses relevance, engagement for that query, and quality. Write the title
  and first lines for the person searching.
- **Tags**: "minimal role", useful mainly for common misspellings. Do not spend effort
  there, and never paste lists of tags into the description: that breaks the spam policy.
- Publish time, upload frequency and a changed title do not by themselves decide
  long-term performance. A new title matters only if viewers react differently.
- Avoid ALL CAPS and "!!!!!" in titles; YouTube advises against both.
- The title and thumbnail must describe the video that follows.

## Writing for the user

Offer 3 to 5 clearly different titles, each with the promise it makes, and check that the
video keeps it. Ask for the transcript or an outline rather than inventing content.
Titles can be tested in YouTube: see `youtube-ctr-tests`. Never upload or change a live
video without the user's explicit go-ahead.
