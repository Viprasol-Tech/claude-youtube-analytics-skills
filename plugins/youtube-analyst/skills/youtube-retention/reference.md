# Sources (checked 16 December 2026)

- Reading the report, intro, spikes, dips, typical retention, 100-view minimum: https://support.google.com/youtube/answer/9314415
- Average percentage viewed and stayed to watch: https://support.google.com/youtube/answer/12220281
- API report and metrics: https://developers.google.com/youtube/analytics/channel_reports , https://developers.google.com/youtube/analytics/metrics , https://developers.google.com/youtube/analytics/dimensions

The help page does not describe the download of the curve. The file format (100 rows, positions 0 to 99)
was read from public exports. The API labels each interval by its end (0.01 to 1.0); lining this up with
Studio's 0 to 99 is this pack's inference. A drop must be 4 robust standard deviations
and at least half a point steeper than the median of the 12 steps around it and, with --views, more
viewers than a Poisson count explains (5% for the whole curve). These are the tool's own thresholds, not
YouTube's. In simulated curves with a steady loss of viewers, 1% to 4% showed a false drop.
