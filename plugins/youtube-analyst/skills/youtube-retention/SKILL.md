---
name: youtube-retention
description: Turn a YouTube audience retention curve into exact timestamps where viewers left or rewatched, with the words spoken there - from the CSV downloaded from the retention chart in YouTube Studio or the Analytics API report (audienceWatchRatio). Separates real drops from the usual decline and from noise on small videos, reads the intro (30 seconds), compares two videos at the same moments, and maps drops to captions (SRT or VTT). Use when a creator asks why viewers leave, where people drop off, how to read the retention graph, how to improve average view duration or watch time, or wants script and editing changes based on retention.
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/scripts/yt_retention.py *)
---

# YouTube retention

Every curve falls. The useful question is where it falls **faster than its own usual
decline**, and what was on screen then. Facts checked 16 December 2026; sources in
[reference.md](reference.md).

## Get the data

- **Studio**: open the video > Insights > the audience retention chart > download. The
  file (`All.csv`, or `Organic.csv` without ad traffic) has 100 rows: position 0 to 99%
  and "Absolute audience retention (%)". The menu path can change; the columns matter.
- **Analytics API**: `dimensions=elapsedVideoTimeRatio`,
  `metrics=audienceWatchRatio,relativeRetentionPerformance`, one video per request.
- **Captions** of the same video (`.srt` or `.vtt`) to see what was said.

## Run it

```bash
python ${CLAUDE_SKILL_DIR}/scripts/yt_retention.py show All.csv --duration 8:32 --views 5400 --srt captions.srt
python ${CLAUDE_SKILL_DIR}/scripts/yt_retention.py compare new.csv 8:32 old.csv 9:10
```

**Always give `--views`**: on a small video a 1-point step is one or two people, and only
with the view count can the tool hide losses that chance explains. Give the true length:
a wrong `--duration` moves every timestamp. The first 30 seconds are not judged, because
every video loses viewers there; read the intro number instead. `compare` puts two videos
side by side at the same seconds and at each quarter.

## Reading the curve

| Shape | YouTube's meaning | Check |
|---|---|---|
| Intro (share left after 30 s) | did the opening match the title and thumbnail | does the video deliver its promise at once? logo, greeting, recap? |
| Sudden drop | skipped or left | sponsor, tangent, "before we start", the answer already given |
| Rise | rewatched or shared, **or unclear** | a good moment to lead with, or text shown too briefly |
| Flat | watched through | do more of this |
| Slow decline | normal | nothing to fix |

- One point covers 1% of the video: 5 seconds in an 8-minute video, over a minute in a
  2-hour one, where the 30-second intro cannot be measured from this file at all. The
  cause is usually a few seconds **before** the drop.
- Over 100% is normal: people rewatch.
- YouTube publishes **no number** for good retention. Compare with the channel's own videos
  of similar length (Studio's "typical retention" uses the last 10).
- `relativeRetentionPerformance` (API only) compares with all videos of similar length:
  0.5 is the median.
- YouTube shows key moments only from 100 views and 60 seconds. Below that, treat any
  finding as a hint at most.
- Average percentage viewed counts only viewers who stayed past the start. For Shorts read
  it together with "Stayed to watch".

## From curve to edit

1. Watch from 10 seconds before each drop. Describe what is there; do not guess from the
   transcript alone.
2. Offer one change per drop: cut, move later, shorten, or show instead of tell.
3. Look for the same cause in several videos before making it a rule.
4. Published videos can be trimmed in Studio's editor; otherwise apply it to the next one.
5. Check the next video at the same moments with `compare`.

Do not tell a creator to remove sponsors, calls to action or pauses only because they
cause a dip: weigh the loss against what they earn or explain.

To re-cut the video itself, use
[claude-video-editing-skills](https://github.com/Viprasol-Tech/claude-video-editing-skills).
