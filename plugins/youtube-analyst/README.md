# YouTube Analyst

Skills that read a creator's own YouTube Studio export and answer with honest statistics: which videos are
really unusual for the channel, whether a click-through-rate change came from the thumbnails or from the
traffic, where viewers leave and what was said there, and whether a title, description and chapters meet
YouTube's documented limits. Two more skills cover monetisation and disclosure rules and safe use of the
YouTube APIs.

## Try it

1. "Here is my Studio export, Table data.csv. Which videos are really unusual for my channel?"
2. "My CTR dropped this month. Are my thumbnails worse? Here are my traffic source exports for both periods."
3. "Where do viewers leave this 8:20 video? Here are the retention CSV and the captions."
4. "Check this title, description and chapters before I upload."

To get an export: YouTube Studio > Insights > Advanced Mode > Export current view > CSV, with Studio set to English.

## Skills

- **youtube-channel-report**: videos outside the channel's own normal range, with the uncertainty of each CTR
- **youtube-ctr-tests**: significance, sample size, and traffic mix versus click rate
- **youtube-retention**: drops and rises with timestamps and the words spoken there
- **youtube-metadata-check**: title, description, chapters, hashtags and tags against the documented limits
- **youtube-policy-check**: Partner Program, AI disclosure, copyright and sponsorship rules, with sources
- **youtube-data-api**: quota, uploads and OAuth, and how to avoid publishing or erasing something by accident

## What it runs, reads and sends

- Runs three Python scripts from this folder: `yt_studio.py`, `yt_retention.py` and `yt_meta_check.py`. They use only the
  Python standard library (3.10 or newer).
- The scripts read only the files you name, print a report, and write nothing.
- Nothing is sent anywhere: the scripts make no network calls, collect no data and need no login or API key.
- The plugin never changes anything on YouTube. The API skill explains code you may run yourself and asks for your
  clear approval before any upload, edit or deletion.

## If something does not work

- "not a Studio 'Table data.csv'": switch Studio to English and export again, or check that you picked `Table data.csv`
  and not `Chart data.csv` or `Totals.csv` from the zip.
- "fewer than 8 videos": the channel is too small for a fair comparison. That is the answer, not an error.
- Anything else: open an issue at https://github.com/Viprasol-Tech/claude-youtube-analytics-skills/issues (header line only, never
  real channel data) or write to support@viprasol.com.

Findings describe what happened, not why. Policy notes are general information, not legal advice. Not affiliated with YouTube or
Google. MIT licence. Made by Viprasol Tech, https://viprasol.com.
