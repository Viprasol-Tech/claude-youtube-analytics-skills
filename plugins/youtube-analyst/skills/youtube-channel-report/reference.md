# Sources (checked 16 December 2026)

- Export, Advanced Mode, 500-row limit, deleted videos: https://support.google.com/youtube/answer/9717005
- Impression and CTR definitions: https://support.google.com/youtube/answer/9314486 ; the 2% to 10% range and what moves CTR: https://support.google.com/youtube/answer/7628154
- View counting changes: https://developers.google.com/youtube/analytics/revision_history , https://support.google.com/youtube/answer/12220281 , Shorts in 2025: https://support.google.com/youtube/answer/10059070
- What does and does not affect performance (publish time, frequency, tags): https://support.google.com/youtube/answer/141805
- Ask Studio: https://support.google.com/youtube/answer/16291691
- Wilson interval: NIST e-Handbook https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm

The help page does not document the file format. File names, columns, the Total row, number and
date formats were read from more than 20 public exports from 2022 to November 2026; the change from
"Impressions" to "Thumbnail impressions" appears in files between 13 and 31 August 2026. No
announcement of the rename was found.

The tool's own choices, not YouTube rules: 1,000 impressions before a CTR is judged, at least 8
videos per group, and "unusual" measured in robust standard deviations (median and median absolute
deviation) on a log scale, with the CTR sampling error added. The cut-off runs from 6.0 for 8 videos to
4.1 for 50 or more. It was set by simulation so that a group with nothing unusual gets a flag in under
5% of cases; the self-test repeats a short version of that simulation.
