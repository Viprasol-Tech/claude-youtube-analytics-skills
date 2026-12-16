---
name: youtube-channel-report
description: Read a YouTube Studio export (Advanced Mode, Table data.csv) and say which videos are really unusual for that channel - views, thumbnail click-through rate (CTR) with its uncertainty, average view duration, percentage viewed, Shorts and long videos kept apart - without calling noise a trend. Handles the column names YouTube changed in 2026 (Impressions is now Thumbnail impressions), the August and November 2026 changes to how views are counted, the Total row, 500-row limit and non-English exports. Use when a creator shares a Studio or YouTube Analytics CSV, asks for a channel audit, which videos did best or worst and why, whether views dropped, or what to make next based on their data.
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/scripts/yt_studio.py *)
---

# YouTube channel report

Most channel "audits" rank videos and invent a reason for each. Start with the
question that comes first: is this video outside what is normal for *this*
channel? Facts checked 16 December 2026; sources in [reference.md](reference.md).

## Get the export

Studio > Insights (formerly Analytics) > **Advanced Mode** > Content > choose metrics >
**Export current view** > CSV. Ask for these metrics: engaged views, thumbnail
impressions, thumbnail click-through rate, average view duration, average
percentage viewed, stayed to watch. Set Studio to English first. The zip holds three
files:

| File | What it is |
|---|---|
| `Table data.csv` | one row per video, with a `Total` row first: **use this one** |
| `Chart data.csv` | daily values for a few charted videos |
| `Totals.csv` | despite its name, a daily series of one metric |

## Run it

```bash
python ${CLAUDE_SKILL_DIR}/scripts/yt_studio.py report "Table data.csv"
```

It compares each video with the channel's own median and normal spread, adds the
sampling error of its CTR, and lists only what falls clearly outside. The cut-off is
strict: in simulated channels where nothing was unusual it raised a flag in under 5% of
cases. The "most viewed" line is only a ranking. "No video stands out" is a real answer; do not go looking for a story anyway. It
does not judge a CTR under 1,000 impressions or a group of fewer than 8 videos.
Everything stays on this computer.

## Reading the numbers correctly

- **Views changed meaning twice in 2026.** Since August they count from the first
  frame on every format; since 16 November they include estimated co-viewers on TVs.
  A jump across those dates may be counting, not growth. Use **Engaged views** for
  any before/after comparison.
- **CTR**: YouTube says half of all channels and videos sit between 2% and 10%, so
  half do not. It usually falls when a video is shown more widely. A high CTR on few
  impressions is normally the loyal audience, not a great thumbnail.
- CTR x impressions is not Views: views also come from places with no counted
  thumbnail.
- Average percentage viewed can pass 100% on Shorts (rewatches). Short videos keep a
  larger share than long ones, so compare videos of similar length.
- Blank means "no data", not zero. The zero for unique viewers in the `Total` row
  also means "not available".
- Rows do not add up to the total: deleted videos count only in the total, and
  exports stop at 500 rows.
- New videos have had less time. Compare at the same age when you can.

## Writing the report

1. One paragraph: what is normal for this channel (medians, Shorts and long apart).
2. The few videos above and below it, with the number and its range.
3. For each, what to check, not a verdict: traffic sources (`youtube-ctr-tests`), the
   retention curve (`youtube-retention`), topic, length, publish date.
4. One or two next steps the creator can test. Say "consistent with", never "because".

Do not produce a made-up score or a growth forecast. Do not claim that publish time,
upload frequency, breaks or tags explain a result: YouTube says these have little or no
effect on long-term performance. If the file is missing a metric, say so and ask.

YouTube's own **Ask Studio** can answer quick questions about a channel. Use this skill
when the creator wants the arithmetic shown, the file kept local, or a second opinion.
