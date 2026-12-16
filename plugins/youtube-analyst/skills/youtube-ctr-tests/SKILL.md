---
name: youtube-ctr-tests
description: Decide whether a YouTube thumbnail or title change really worked - click-through-rate (CTR) differences with confidence intervals and a significance test, how many impressions a test needs, and a split of a CTR change into traffic mix versus better click rates per source (Browse, Suggested, Search), because total CTR can fall while every source improves. Explains YouTube's built-in A/B testing (Test and Compare) for titles and thumbnails, which picks the winner by watch time share and not by CTR. Use when someone asks which thumbnail or title is better, why CTR dropped, if a new thumbnail helped, what a good CTR is, or how long to run an A/B test.
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/../youtube-channel-report/scripts/yt_studio.py *)
---

# Did the thumbnail or title work?

Three questions get mixed up: is the difference bigger than chance, did the audience
change, and did the *thumbnail* cause it. Only the third needs an experiment. Facts
checked 16 December 2026; sources in [reference.md](reference.md).

## Best answer: YouTube's own A/B test

In Studio on desktop, with Advanced features. Up to **3** titles, thumbnails or
combinations, shown at the same time to different viewers, for up to **2 weeks**.

- The winner is chosen by **watch time share**, not CTR. A thumbnail that gets more
  clicks and shorter views can lose.
- Results: *Winner* (statistically significant), *Performed same*, *Inconclusive*. With no
  winner YouTube keeps the first option.
- Not for Shorts, made-for-kids, mature or private videos, or scheduled lives.
- Changing the title or thumbnail during the test ends it.
- If any option is under 1280x720, all are shown at 854x480. Upload 1280x720 or more
  (3840x2160 recommended, up to 50 MB).
- Make the options clearly different, and start with older videos: less to lose.

Swapping a thumbnail by hand and comparing "before and after" is not a test: the
traffic changes as a video ages.

## Did CTR change because of the traffic?

Export the **Traffic source** view for two periods of equal length:

```bash
python ${CLAUDE_SKILL_DIR}/../youtube-channel-report/scripts/yt_studio.py mix before.csv after.csv
```

It splits the change into "impressions came from elsewhere" and "click rates inside
each source changed", and says when the second part is only noise. Export both files in
the same language, or the sources will not match. Home (Browse) normally has a lower CTR than Search, so a video that
breaks out on Home loses total CTR **while doing better everywhere**. Judge the
thumbnail by the rows, not the total.

## Is a difference bigger than chance?

```bash
python ${CLAUDE_SKILL_DIR}/../youtube-channel-report/scripts/yt_studio.py compare "Table data.csv" VIDEO_A VIDEO_B
python ${CLAUDE_SKILL_DIR}/../youtube-channel-report/scripts/yt_studio.py plan --ctr 5 --lift 20
```

- 5% against 7% on 1,000 impressions each is **not** significant (p = 0.06). The same
  rates on 10,000 each are.
- From a 5% CTR, seeing a 20% relative improvement (5% to 6%) takes about 8,200
  impressions per option; a 10% one takes about 31,000.
- Real uncertainty is wider than any formula says, because the same viewer can be shown
  a thumbnail several times.
- Two different videos differ in topic, age and audience. A small p-value says the rates
  differ, not that the thumbnail did it.
- Checking twenty pairs at 5% gives about one false alarm. Decide what to compare first.

## Advice to give

- Never promise a CTR. There is no target number: compare with the same channel, the same
  traffic source and a similar age.
- High CTR with short views and fewer impressions than usual is the pattern YouTube
  describes for clickbait. Fix the promise, not the picture.
- A title or thumbnail must show what the video delivers. Maliciously misleading ones
  break the spam policy and can cost strikes.
